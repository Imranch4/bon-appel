"""La liste du matin : télécharge les dernières annonces et garde celles qui passent l'entrée.

C'est le premier maillon de l'application. Le tri par catégorie se fait ensuite, dans src/liste.py.
Usage pour essayer : python src/journee.py            (comme ce matin)
                     python src/journee.py 2026-06-25 (comme ce matin-là)
"""
import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from boamp import exporter
from contenu import extraire, masquer
from regles import REGLES

ENTREE = REGLES["entree"]
PARIS = ZoneInfo("Europe/Paris")
CHAMPS = ["idweb", "objet", "nomacheteur", "dateparution", "datelimitereponse", "descripteur_libelle",
          "annonce_lie", "url_avis", "donnees"]


def passe_l_entree(descripteurs: list[str] | None, cpv_principal: str | None) -> bool:
    """Vrai si l'annonce a un mot-clé informatique officiel OU un code CPV informatique."""
    mot_cle = any(d in ENTREE["descripteurs"] for d in descripteurs or [])
    return mot_cle or (cpv_principal or "").startswith(tuple(ENTREE["cpv"]))


def premier_jour(matin: date) -> date:
    """Premier jour à montrer : le jour de semaine précédent. Le lundi, on repart du vendredi.

    À 8 h, une grande partie des annonces du jour n'est pas encore en ligne
    (docs/04_architecture.md). Celles qui arrivent plus tard sont donc vues le lendemain.
    """
    jour = matin - timedelta(days=1)
    while jour.weekday() >= 5:  # 5 = samedi, 6 = dimanche
        jour -= timedelta(days=1)
    return jour


def heure_de_paris(instant: str | None) -> str | None:
    """Le BOAMP écrit 10 h, en temps universel, pour une limite fixée à 12 h à Paris en été."""
    return datetime.fromisoformat(instant).astimezone(PARIS).isoformat(timespec="minutes") if instant else None


def preparer(brute: dict) -> dict:
    """Garde seulement ce qui sera trié et affiché. Le champ « donnees », qui contient
    les noms et les e-mails, n'est pas recopié : il disparaît de la mémoire ici."""
    marche = extraire(brute["donnees"])
    return {
        "idweb": brute["idweb"],
        "objet": masquer(brute.get("objet") or ""),
        "description": marche["description"],
        "acheteur": masquer(brute.get("nomacheteur") or ""),
        "date_parution": brute["dateparution"],
        "date_limite": heure_de_paris(brute.get("datelimitereponse")),
        "remplace": brute.get("annonce_lie") or [],  # une correction cite l'annonce qu'elle corrige
        "lien": brute.get("url_avis"),
        "cpv": marche["cpv_principal"],
        "gardee": passe_l_entree(brute.get("descripteur_libelle"), marche["cpv_principal"]),
    }


def avis_du_matin(matin: date, depuis: date | None = None, attente: int = 120) -> list[dict]:
    """Avis de marché parus depuis le jour de semaine précédent, sans leurs contacts.

    `depuis` permet de remonter plus loin, après des vacances ou un jour férié.
    """
    filtre = (f"nature_libelle='Avis de marché' and dateparution>=date'{depuis or premier_jour(matin)}' "
              f"and dateparution<=date'{matin}'")
    return [preparer(a) for a in exporter(CHAMPS, filtre, attente)]


def main() -> None:
    matin = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    avis = avis_du_matin(matin)
    gardes = [a for a in avis if a["gardee"]]
    print(f"Du {premier_jour(matin):%d/%m/%Y} au {matin:%d/%m/%Y} : "
          f"{len(avis)} avis de marché, {len(gardes)} passent l'entrée")
    for a in gardes:
        print(f"- {a['objet'][:100]}\n  limite : {a['date_limite']}  {a['lien']}")


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
