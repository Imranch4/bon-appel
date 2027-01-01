"""Étiquette des annonces avec le grand modèle, sur la carte graphique gratuite de Google Colab.

Usage : python src/etiqueter.py essai         (le petit lot, pour vérifier l'accord)
        python src/etiqueter.py entrainement  (seulement si l'essai est réussi)
        python src/etiqueter.py test          (de même ; ces réponses servent seulement à noter le grand modèle)
Ce programme n'a besoin d'aucune bibliothèque : il lit les fichiers préparés par src/emballer_colab.py
et parle au modèle avec Ollama. Une coupure ne fait rien perdre : il reprend où il s'était arrêté.
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

DONNEES = Path(__file__).resolve().parent.parent / "colab"
OLLAMA = "http://127.0.0.1:11434/api/generate"
MODELE = os.environ.get("MODELE", "grand-modele")
CONTEXTE = 5120  # nombre maximal de morceaux de mots lus à la fois : le guide et une annonce
COLONNES = ["idweb", "categorie", "secondes", "morceaux_lus"]


def lire_lot(lot: str) -> list[dict]:
    return [json.loads(l) for l in (DONNEES / f"{lot}.jsonl").read_text(encoding="utf-8").split("\n") if l]


def question(annonce: dict, longueur_max: int) -> str:
    return (f"TITRE : {annonce['objet']}\nDESCRIPTION : {annonce['description'][:longueur_max]}\n\n"
            "Quelle est la catégorie de cette annonce ? Réponds seulement avec ce JSON : {\"categorie\": \"...\"}")


def schema(categories: list[str]) -> dict:
    """Oblige le modèle à répondre par une des catégories."""
    return {"type": "object", "required": ["categorie"],
            "properties": {"categorie": {"type": "string", "enum": categories}}}


def demander(annonce: dict, reglages: dict) -> dict:
    """Pose la question au modèle installé sur la même machine."""
    corps = json.dumps({"model": MODELE, "system": reglages["consigne"],
                        "prompt": question(annonce, reglages["longueur_max"]), "format": schema(reglages["categories"]),
                        "stream": False, "keep_alive": "1h",
                        "options": {"temperature": 0, "seed": 0, "num_ctx": CONTEXTE, "num_predict": 40}}).encode()
    debut = time.perf_counter()
    with urllib.request.urlopen(urllib.request.Request(OLLAMA, corps, {"Content-Type": "application/json"}),
                                timeout=600) as reponse:
        r = json.load(reponse)
    lus = r.get("prompt_eval_count", 0)
    if lus > CONTEXTE - 60:
        raise RuntimeError(f"Annonce {annonce['idweb']} trop longue : le début du guide serait oublié")
    categorie = json.loads(r["response"])["categorie"]
    if categorie not in reglages["categories"]:
        raise RuntimeError(f"Réponse inattendue : {categorie}")
    return {"idweb": annonce["idweb"], "categorie": categorie,
            "secondes": round(time.perf_counter() - debut, 2), "morceaux_lus": lus}


def deja_faites(fichier: Path) -> dict[str, dict]:
    if not fichier.exists():
        return {}
    with open(fichier, encoding="utf-8", newline="") as f:
        # Après une coupure, la dernière ligne peut être incomplète : elle est refaite.
        return {l["idweb"]: l for l in csv.DictReader(f) if l.get("morceaux_lus")}


def etiqueter(annonces: list[dict], fichier: Path, reglages: dict) -> dict[str, str]:
    """Étiquette ce qui reste à faire et écrit chaque réponse tout de suite."""
    faites = deja_faites(fichier)
    with open(fichier, "w", encoding="utf-8", newline="") as f:
        ecrivain = csv.DictWriter(f, COLONNES, lineterminator="\n")
        ecrivain.writeheader()
        ecrivain.writerows(faites.values())
        f.flush()
        reste = [a for a in annonces if a["idweb"] not in faites]
        debut = time.perf_counter()
        for n, annonce in enumerate(reste, 1):
            faites[annonce["idweb"]] = ligne = demander(annonce, reglages)
            ecrivain.writerow(ligne)
            f.flush()
            if n % 25 == 0 or n == len(reste):
                restantes = (time.perf_counter() - debut) / n * (len(reste) - n) / 60
                print(f"{len(faites)} annonces sur {len(annonces)}, encore environ {restantes:.0f} min", flush=True)
    return {i: l["categorie"] for i, l in faites.items()}


def main() -> None:
    lecture = argparse.ArgumentParser()
    lecture.add_argument("action", choices=["essai", "entrainement", "test"])
    lecture.add_argument("--sortie", type=Path, required=True)
    options = lecture.parse_args()
    options.sortie.mkdir(parents=True, exist_ok=True)
    reglages = json.loads((DONNEES / "reglages.json").read_text(encoding="utf-8"))
    bilan = options.sortie / "essai.json"

    if options.action == "essai":
        reponses = etiqueter(lire_lot("petit_lot"), options.sortie / "petit_lot_grand_modele.csv", reglages)
        attendues = reglages["petit_lot"]
        accord = sum(reponses[i] == c for i, c in attendues.items()) / len(attendues)
        bilan.write_text(json.dumps({"modele": reglages["modele"], "annonces": len(attendues), "accord": round(accord, 3),
                                     "reussi": accord >= reglages["accord_minimum"]}, indent=2), encoding="utf-8")
        print(f"\nAccord avec le petit lot : {accord:.0%} (minimum : {reglages['accord_minimum']:.0%})")
        print("Essai réussi : la suite peut commencer." if accord >= reglages["accord_minimum"]
              else "Essai insuffisant : la suite ne se lancera pas. Continue jusqu'au téléchargement.")
        return
    if not bilan.exists() or not json.loads(bilan.read_text(encoding="utf-8"))["reussi"]:
        print("Rien à faire ici : l'essai n'est pas réussi.")
        return
    etiqueter(lire_lot(options.action), options.sortie / f"{options.action}_grand_modele.csv", reglages)
    print("Terminé.")


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
