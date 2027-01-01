"""Tire au sort les annonces à étiqueter, selon config/regles.toml.

Usage : python src/tirer_lot.py petit_lot   (ou test, ou entrainement ; Ollama doit tourner : « ollama serve »)
Fichiers créés dans data/annotation/ :
- <lot>.jsonl : les annonces, mélangées, avec seulement le titre et la description ;
- <lot>_origine.csv : d'où vient chaque annonce. À ne pas ouvrir avant d'avoir fini,
  car savoir qu'une annonce est « proche de la data » influencerait la réponse.
"""
import csv
import hashlib
import json
import random
import re
import sys
from datetime import date

from annotation import ANNOTATION, lire_lot
from contenu import masquer
from faisabilite import RACINE, RESULTATS, charger, former_groupes, lignes, normaliser, premieres_parutions
from journee import passe_l_entree
from mesurer_besoin import mois_entre
from regles import REGLES
from telecharger_echantillon import tout_telecharger

GRAINE = 2026  # même tirage à chaque lancement
# Le début de toutes les données : il sert à savoir quand un marché est apparu pour la première fois.
DEBUT_HISTORIQUE, FIN_HISTORIQUE = REGLES["periodes"]["entrainement"][0], REGLES["periodes"]["test"][1]


def cas_du_guide() -> set[str]:
    """Les exemples du guide sont exclus : leur réponse y est écrite."""
    return set(re.findall(r"idweb:(\d\d-\d+)", (RACINE / "docs" / "guide_annotation.md").read_text(encoding="utf-8")))


def choisir_candidates(fiches: list[dict], avis: list[dict], debut: date, fin: date, exclues: set[str]) -> list[dict]:
    """Une annonce par marché : la première, si le marché est apparu pendant la période."""
    groupes = former_groupes(fiches)
    premiere = premieres_parutions(fiches, groupes)
    interdits = {groupes[i] for i in exclues if i in groupes}
    vus: dict[str, dict] = {}
    for a in sorted(avis, key=lambda a: (a["dateparution"], a["idweb"])):
        g = groupes[a["idweb"]]
        if g not in interdits and debut <= premiere[g] < fin:
            vus.setdefault(g, a)
    return list(vus.values())


def sans_copies(annonces: list[dict], autres: list[dict]) -> list[dict]:
    """Retire les textes identiques entre eux, ou déjà présents dans un autre lot.

    Deux acheteurs différents publient parfois le même texte : le modèle l'aurait appris avant le test.
    """
    texte = lambda a: normaliser(f"{a['objet']} {a['description']}")
    vus = {texte(a) for a in autres}
    gardees = []
    for a in annonces:
        if (t := texte(a)) not in vus:
            vus.add(t)
            gardees.append(a)
    return gardees


def repartir(entree: list[dict], hors_entree: list[dict], notes: dict[str, list[float]], effectifs: dict[str, int],
             hasard: random.Random) -> list[dict]:
    """Choisit les annonces de chaque origine et leur donne un poids.

    Le poids dit combien d'annonces chacune représente : il servira à décrire la vraie matinée.
    """
    restantes = list(range(len(entree)))
    choix = []
    for theme in ("data_ia", "cybersecurite"):
        n = effectifs[f"proches_{theme}"]
        proches = sorted(restantes, key=lambda i: -notes[theme][i])[:n]
        restantes = [i for i in restantes if i not in set(proches)]
        choix += [{**entree[i], "origine": f"proches_{theme}", "poids": 1.0} for i in proches]
    for origine, reserve in (("autres_de_l_entree", [entree[i] for i in restantes]), ("hors_entree", hors_entree)):
        n = effectifs[origine]
        choix += [{**a, "origine": origine, "poids": len(reserve) / n} for a in hasard.sample(reserve, n)]
    hasard.shuffle(choix)
    return choix


def empreinte(idwebs: list[str]) -> str:
    """Un code court qui change si une seule annonce change : il prouve que le tirage n'a pas été retouché."""
    return hashlib.sha256("\n".join(sorted(idwebs)).encode()).hexdigest()


def main() -> None:
    lot = sys.argv[1] if len(sys.argv) > 1 else ""
    if lot not in REGLES["tirage"]:
        sys.exit(f"Indique le lot à tirer : {' ou '.join(REGLES['tirage'])}")
    fichier = ANNOTATION / f"{lot}.jsonl"
    if fichier.exists():
        sys.exit(f"{fichier.name} existe déjà : un lot n'est tiré qu'une fois.")
    from ressemblance import ressemblances  # ici, pour que les tests n'aient pas besoin d'Ollama

    debut, fin = REGLES["periodes"][lot]
    tout_telecharger(mois_entre(debut, fin), mois_entre(DEBUT_HISTORIQUE, FIN_HISTORIQUE))
    base = charger([d for d, _ in mois_entre(DEBUT_HISTORIQUE, FIN_HISTORIQUE)], [d for d, _ in mois_entre(debut, fin)])
    fiches = lignes(base, "select idweb, objet, nomacheteur, contractfolderid, annonce_lie, dateparution from fiches")
    avis = lignes(base, "select idweb, dateparution, objet, description, descripteur_libelle, cpv_principal from complet")
    candidates = choisir_candidates(fiches, avis, debut, fin, cas_du_guide())
    for a in candidates:
        a["objet"], a["description"] = masquer(a["objet"] or ""), masquer(a["description"] or "")
    if lot == "entrainement":
        avant = len(candidates)
        candidates = sans_copies(candidates, lire_lot("petit_lot") + lire_lot("test"))
        print(f"{avant - len(candidates)} textes en double retirés", flush=True)
    entree = [a for a in candidates if passe_l_entree(a["descripteur_libelle"], a["cpv_principal"])]
    hors_entree = [a for a in candidates if not passe_l_entree(a["descripteur_libelle"], a["cpv_principal"])]
    print(f"{len(avis)} avis, {len(candidates)} marchés apparus dans la période, dont {len(entree)} dans l'entrée", flush=True)

    hasard = random.Random(GRAINE)
    choix = repartir(entree, hors_entree, ressemblances(entree), REGLES["tirage"][lot], hasard)
    # Annonces du test que la deuxième personne étiquettera aussi, tirées au hasard parmi toutes.
    doubles = set(hasard.sample([a["idweb"] for a in choix], REGLES["accord"]["annonces_en_double"])) if lot == "test" else set()

    ANNOTATION.mkdir(parents=True, exist_ok=True)
    with open(ANNOTATION / f"{lot}_origine.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.writer(f, lineterminator="\n")
        ecrivain.writerow(["idweb", "origine", "poids"])
        ecrivain.writerows([a["idweb"], a["origine"], round(a["poids"], 4)] for a in sorted(choix, key=lambda a: a["idweb"]))
    fichier.write_text("".join(json.dumps(
        {"idweb": a["idweb"], "objet": a["objet"], "description": a["description"], "double": a["idweb"] in doubles},
        ensure_ascii=False) + "\n" for a in choix), encoding="utf-8")

    chemin = RESULTATS / "05_tirage.json"
    resume = json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {}
    resume[lot] = {
        "tire_le": date.today().isoformat(), "graine": GRAINE, "avis_de_la_periode": len(avis),
        "marches_apparus_dans_la_periode": len(candidates), "dans_l_entree": len(entree), "hors_entree": len(hors_entree),
        "annonces_tirees": REGLES["tirage"][lot], "total": len(choix),
        "empreinte": empreinte([a["idweb"] for a in choix]),
    }
    chemin.write_text(json.dumps(resume, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resume[lot], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
