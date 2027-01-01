"""Lit les lots à étiqueter et enregistre les réponses. La page se trouve dans app/annoter.py."""
import csv
import hashlib
import json
import os
from pathlib import Path

from regles import CATEGORIES, RACINE, REGLES

# Un autre dossier peut être indiqué pour essayer la page sans toucher aux vraies réponses.
ANNOTATION = Path(os.environ.get("DOSSIER_ANNOTATION", RACINE / "data" / "annotation"))
GUIDE = RACINE / "docs" / "guide_annotation.md"
COLONNES = ["idweb", "categorie", "hesitation", "note"]


def lire_lot(lot: str, personne: str = "personne_1", dossier: Path = ANNOTATION) -> list[dict]:
    """Annonces à étiqueter. La deuxième personne ne voit que celles du test choisies pour mesurer l'accord."""
    fichier = dossier / f"{lot}.jsonl"
    if not fichier.exists():
        return []
    annonces = [json.loads(l) for l in fichier.read_text(encoding="utf-8").split("\n") if l]
    return annonces if personne == "personne_1" else [a for a in annonces if a["double"]]


def fichier_reponses(lot: str, personne: str, dossier: Path = ANNOTATION) -> Path:
    return dossier / f"{lot}_reponses_{personne}.csv"


def lire_reponses(lot: str, personne: str, dossier: Path = ANNOTATION) -> dict[str, dict]:
    """{numéro d'annonce: réponse}, dans l'ordre où elles ont été données."""
    fichier = fichier_reponses(lot, personne, dossier)
    if not fichier.exists():
        return {}
    with open(fichier, encoding="utf-8", newline="") as f:
        return {l["idweb"]: l for l in csv.DictReader(f)}


def enregistrer(lot: str, personne: str, idweb: str, categorie: str, hesitation: bool = False, note: str = "",
                dossier: Path = ANNOTATION) -> None:
    """Ajoute ou remplace une réponse. Le fichier est réécrit à part, puis échangé :
    une coupure de courant ne peut pas laisser un fichier à moitié écrit."""
    if categorie not in CATEGORIES:
        raise ValueError(f"catégorie inconnue : {categorie}")
    reponses = lire_reponses(lot, personne, dossier)
    reponses[idweb] = {"idweb": idweb, "categorie": categorie, "hesitation": "oui" if hesitation else "",
                       "note": " ".join(note.split())}
    fichier = fichier_reponses(lot, personne, dossier)
    provisoire = fichier.with_suffix(".tmp")
    with open(provisoire, "w", encoding="utf-8", newline="") as f:
        ecrivain = csv.DictWriter(f, COLONNES, lineterminator="\n")
        ecrivain.writeheader()
        ecrivain.writerows(reponses.values())
    provisoire.replace(fichier)


def premiere_sans_reponse(annonces: list[dict], reponses: dict[str, dict]) -> int | None:
    return next((i for i, a in enumerate(annonces) if a["idweb"] not in reponses), None)


def empreinte_du_guide(guide: Path = GUIDE) -> str:
    """Un code court qui change si un seul mot du guide change."""
    return hashlib.sha256(guide.read_text(encoding="utf-8").encode()).hexdigest()


def raison_du_verrou(dossier: Path = ANNOTATION, guide: Path = GUIDE,
                     guide_fige: str = REGLES["guide"]["empreinte"]) -> str | None:
    """Dit pourquoi le test est fermé, ou None s'il est ouvert. Ordre : petit lot, guide figé, puis test."""
    petit_lot = lire_lot("petit_lot", dossier=dossier)
    reponses = lire_reponses("petit_lot", REGLES["accord"]["petit_lot_etiquete_par"], dossier)
    if not petit_lot or premiere_sans_reponse(petit_lot, reponses) is not None:
        return "Le test s'ouvrira quand le petit lot sera entièrement étiqueté."
    if not guide_fige:
        return "Le test s'ouvrira quand le guide sera figé."
    if guide_fige != empreinte_du_guide(guide):
        return "Le guide a changé depuis qu'il a été figé. Il faut d'abord comprendre pourquoi."
    return None
