"""Interroge le grand modèle chez OVHcloud. Une option payante : il faut une clé dans le fichier .env.

Usage : python src/grand_modele_en_ligne.py   (range le petit lot, puis compare avec les réponses de Colab)
À faire une fois avant d'utiliser le grand modèle dans l'application.
Une coupure ne fait rien perdre : le programme reprend où il s'était arrêté.
Résultat : docs/resultats/09_en_ligne.json
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np

from annotation import ANNOTATION, CATEGORIES, lire_lot, lire_reponses
from contenu import masquer
from emballer_colab import consigne
from etiqueter import COLONNES, deja_faites, question, schema
from faisabilite import RACINE, RESULTATS
from regles import REGLES

GRAND = REGLES["grand_modele"]
EN_LIGNE = GRAND["en_ligne"]
REPONSES = ANNOTATION / "petit_lot_en_ligne.csv"
BILAN = RESULTATS / "09_en_ligne.json"
ESSAIS = 5
ATTENTE_MAXIMALE = 120  # secondes ; au-delà, la limite du service est atteinte et attendre ne sert à rien


def lire_cle(fichier: Path = RACINE / ".env") -> str:
    """La clé vient du système ou du fichier .env, jamais du code."""
    valeur = os.environ.get("CLE_GRAND_MODELE", "")
    if not valeur and fichier.exists():
        lignes = (l.partition("=") for l in fichier.read_text(encoding="utf-8").splitlines())
        valeur = next((v.strip() for nom, _, v in lignes if nom.strip() == "CLE_GRAND_MODELE"), "")
    if not valeur:
        raise SystemExit("Il manque CLE_GRAND_MODELE dans le fichier .env. Ce service est payant.")
    return valeur


def envoyer(corps: dict) -> dict:
    """Envoie une demande. Si le service est occupé, attend un peu et recommence."""
    demande = urllib.request.Request(EN_LIGNE["adresse"], json.dumps(corps).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {lire_cle()}"})
    for essai in range(1, ESSAIS + 1):
        attente = 10
        try:
            with urllib.request.urlopen(demande, timeout=60) as reponse:
                return json.load(reponse)
        except urllib.error.HTTPError as e:
            attente = int(e.headers.get("retry-after") or attente)
            if essai == ESSAIS or attente > ATTENTE_MAXIMALE or e.code not in (429, 500, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError):
            if essai == ESSAIS:
                raise
        time.sleep(attente)


def ranger(annonce: dict) -> dict:
    """Catégorie d'une annonce. Les e-mails et les téléphones sont masqués avant l'envoi."""
    propre = {c: masquer(annonce[c]) for c in ("objet", "description")}
    forme = {**schema(list(CATEGORIES)), "additionalProperties": False}
    debut = time.perf_counter()
    r = envoyer({"model": EN_LIGNE["modele"], "temperature": 0, "seed": 0, "max_tokens": 40,
                 "messages": [{"role": "system", "content": consigne()},
                              {"role": "user", "content": question(propre, GRAND["longueur_max"])}],
                 "response_format": {"type": "json_schema",
                                     "json_schema": {"name": "reponse", "strict": True, "schema": forme}}})
    categorie = json.loads(r["choices"][0]["message"]["content"])["categorie"]
    if categorie not in CATEGORIES:
        raise ValueError(f"Réponse inattendue : {categorie}")
    return {"idweb": annonce["idweb"], "categorie": categorie, "secondes": round(time.perf_counter() - debut, 2),
            "morceaux_lus": r["usage"]["prompt_tokens"]}


def ranger_le_lot(annonces: list[dict], fichier: Path = REPONSES) -> dict[str, dict]:
    """Range ce qui reste à faire et écrit chaque réponse tout de suite."""
    faites = deja_faites(fichier)
    with open(fichier, "w", encoding="utf-8", newline="") as f:
        ecrivain = csv.DictWriter(f, COLONNES, lineterminator="\n")
        ecrivain.writeheader()
        ecrivain.writerows(faites.values())
        for annonce in [a for a in annonces if a["idweb"] not in faites]:
            faites[annonce["idweb"]] = ligne = ranger(annonce)
            ecrivain.writerow(ligne)
            f.flush()
    return faites


def comparer_les_reponses(en_ligne: dict[str, dict], colab: dict[str, dict], attendues: dict[str, dict]) -> dict:
    """Le modèle en ligne répond-il comme le modèle testé ? La règle est dans config/regles.toml."""
    n = len(attendues)
    memes = sum(en_ligne[i]["categorie"] == colab[i]["categorie"] for i in attendues)
    accord = sum(en_ligne[i]["categorie"] == r["categorie"] for i, r in attendues.items())
    secondes = [float(r["secondes"]) for r in en_ligne.values()]
    return {"annonces": n, "memes_reponses_que_sur_colab": memes, "accord_avec_les_etiquettes": accord,
            "accord_de_colab_avec_les_etiquettes": sum(colab[i]["categorie"] == r["categorie"] for i, r in attendues.items()),
            "reussi": bool(memes / n >= EN_LIGNE["memes_reponses_minimum"]
                           and accord / n >= REGLES["accord"]["accord_minimum_du_grand_modele"]),
            "secondes": {"mediane": round(float(np.median(secondes)), 2),
                         "95_sur_100_sous": round(float(np.quantile(secondes, 0.95)), 2)},
            "morceaux_lus_en_moyenne": round(float(np.mean([int(r["morceaux_lus"]) for r in en_ligne.values()])))}


def main() -> None:
    reponses = ranger_le_lot(lire_lot("petit_lot"))
    bilan = {"verifie_le": date.today().isoformat(), "modele": EN_LIGNE["modele"], **comparer_les_reponses(
        reponses, lire_reponses("petit_lot", "grand_modele"),
        lire_reponses("petit_lot", REGLES["accord"]["petit_lot_etiquete_par"]))}
    BILAN.write_text(json.dumps(bilan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(bilan, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
