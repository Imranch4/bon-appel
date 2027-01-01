"""La liste du matin, triée et gardée en mémoire. Le service et la page utilisent ces fonctions."""
import logging
import threading
import time
from datetime import date, datetime, timedelta

from contenu import normaliser
from journee import PARIS, avis_du_matin, premier_jour
from trieur import APPLICATION, Trieur, niveau

ATTENTE = 25  # secondes accordées au BOAMP à chaque essai : quelqu'un attend devant la page
PAUSE_APRES_PANNE = 300  # secondes avant de redemander au BOAMP, si une ancienne liste peut être montrée


class DateRefusee(ValueError):
    """Le matin demandé est trop ancien, ou dans le futur."""


class BoampIndisponible(RuntimeError):
    """Le BOAMP ne répond pas, et aucune liste n'est en mémoire."""


def aujourd_hui() -> date:
    """La date à Paris. Le serveur, lui, peut être réglé sur une autre heure."""
    return datetime.now(PARIS).date()


def sans_doublons(avis: list[dict]) -> list[dict]:
    """Retire une annonce si une autre, plus récente, la corrige ou la republie."""
    remplacees = {numero for a in avis for numero in a["remplace"]}
    derniers = {}
    # De la plus ancienne à la plus récente. Les numéros grandissent : 26-99999 vient avant 26-100000.
    for a in sorted(avis, key=lambda a: (a["date_parution"], len(a["idweb"]), a["idweb"])):
        derniers[normaliser(a["objet"]), normaliser(a["acheteur"])] = a
    return [a for a in derniers.values() if a["idweb"] not in remplacees]


def presenter(avis: dict, categorie: str, confiance: float) -> dict:
    """Ce qui sort du service. La description n'est pas envoyée : elle peut citer une personne."""
    lien = avis["lien"] or ""
    return {
        "idweb": avis["idweb"], "titre": " ".join(avis["objet"].split()), "acheteur": avis["acheteur"],
        "categorie": categorie, "confiance": round(confiance, 2), "niveau": niveau(confiance),
        "a_verifier": categorie == "hors_sujet" and confiance < APPLICATION["seuil_a_verifier"],
        "correction": bool(avis["remplace"]), "date_parution": avis["date_parution"], "date_limite": avis["date_limite"],
        "lien": lien if lien.startswith("https://www.boamp.fr/") else None}


def construire(matin: date, trieur: Trieur) -> dict:
    """Télécharge, filtre, retire les doublons et range."""
    avis = avis_du_matin(matin, attente=ATTENTE)
    gardes = sans_doublons([a for a in avis if a["gardee"]])
    annonces = [presenter(a, *reponse) for a, reponse in zip(gardes, trieur.ranger(gardes))]
    return {"matin": matin.isoformat(), "depuis": premier_jour(matin).isoformat(), "avis_lus": len(avis),
            "prepare_a": datetime.now(PARIS).isoformat(timespec="minutes"), "ancienne": False, "annonces": annonces}


class Listes:
    """Garde chaque liste un moment : la visite suivante n'attend pas, et le BOAMP n'est pas trop sollicité."""

    def __init__(self, trieur: Trieur | None = None):
        self.trieur, self.memoire, self.verrou = trieur or Trieur(), {}, threading.Lock()

    def du_matin(self, matin: date | None = None) -> dict:
        present = aujourd_hui()
        matin = matin or present
        if not present - timedelta(days=APPLICATION["jours_visibles"]) <= matin <= present:
            raise DateRefusee(f"Choisis un matin des {APPLICATION['jours_visibles']} derniers jours.")
        with self.verrou:  # deux visites en même temps : un seul téléchargement
            preparee, liste = self.memoire.get(matin, (None, None))
            if liste and time.monotonic() - preparee < 60 * APPLICATION["minutes_en_memoire"]:
                return liste
            try:
                nouvelle = construire(matin, self.trieur)
            except (OSError, EOFError, ValueError, KeyError) as e:
                logging.exception("Liste du %s impossible à préparer", matin)
                if liste:
                    liste = liste | {"ancienne": True}
                    duree = 60 * APPLICATION["minutes_en_memoire"]
                    self.memoire[matin] = (time.monotonic() - duree + PAUSE_APRES_PANNE, liste)
                    return liste
                raise BoampIndisponible("Le BOAMP ne répond pas. Réessaie dans quelques minutes.") from e
            self.memoire = {m: v for m, v in self.memoire.items() if m >= present - timedelta(days=APPLICATION["jours_visibles"])}
            self.memoire[matin] = (time.monotonic(), nouvelle)
            return nouvelle
