"""Bloque une modification si le tri devient moins bon.

Les 150 annonces du petit lot sont téléchargées, nettoyées et rangées comme dans l'application. Les bonnes réponses
viennent d'un modèle d'IA, sans relecture humaine : le contrôle dit si le tri change en mal, pas s'il est parfait.

Usage : python src/controle_qualite.py   (quelques secondes ; code de sortie 1 si une limite est dépassée)
"""
import csv
import sys

import numpy as np

from boamp import exporter
from journee import CHAMPS, preparer
from notes import HORS_SUJET, en_nombres, f1_moyen
from regles import RACINE, REGLES
from trieur import APPLICATION, Trieur

LOT = RACINE / "config" / "petit_lot.csv"


def lire_lot_publie() -> dict[str, str]:
    """Numéro de chaque annonce et catégorie attendue."""
    with open(LOT, encoding="utf-8", newline="") as f:
        return {l["idweb"]: l["categorie"] for l in csv.DictReader(f)}


def telecharger(numeros: list[str]) -> list[dict]:
    """Les annonces, nettoyées par le même code que l'application, dans l'ordre demandé."""
    filtre = "idweb in (" + ",".join(f"'{n}'" for n in numeros) + ")"
    avis = {a["idweb"]: preparer(a) for a in exporter(CHAMPS, filtre, attente=60)}
    if manquantes := [n for n in numeros if n not in avis]:
        raise SystemExit(f"Le BOAMP n'a pas rendu {len(manquantes)} annonces sur {len(numeros)} : {', '.join(manquantes[:5])}")
    return [avis[n] for n in numeros]


def mesurer(vrai: np.ndarray, p: np.ndarray, entree: np.ndarray) -> dict:
    """F1 moyen, et marchés informatiques qui disparaissent : rangés hors sujet sans être montrés « à vérifier »."""
    reponse, confiance = p.argmax(1), p.max(1)
    perdus = entree & (vrai != HORS_SUJET) & (reponse == HORS_SUJET) & (confiance >= APPLICATION["seuil_a_verifier"])
    return {"f1_moyen": round(f1_moyen(vrai, [reponse]), 3), "marches_perdus": int(perdus.sum()), "passent_l_entree": int(entree.sum())}


def juger(mesure: dict, limites: dict) -> list[str]:
    """Les raisons de bloquer. Une liste vide : la modification peut passer."""
    raisons = []
    if mesure["f1_moyen"] < limites["f1_minimum"]:
        raisons.append(f"Le F1 moyen est de {mesure['f1_moyen']:.3f} : il en faut au moins {limites['f1_minimum']:.3f}.")
    if mesure["marches_perdus"] > limites["marches_perdus_maximum"]:
        raisons.append(f"{mesure['marches_perdus']} marchés informatiques disparaissent : {limites['marches_perdus_maximum']} au maximum.")
    if mesure["passent_l_entree"] != limites["passent_l_entree"]:
        raisons.append(f"{mesure['passent_l_entree']} annonces passent l'entrée au lieu de {limites['passent_l_entree']}.")
    return raisons


def main() -> None:
    attendu = lire_lot_publie()
    annonces = telecharger(list(attendu))
    vrai, entree = en_nombres(list(attendu.values())), np.array([a["gardee"] for a in annonces])
    mesure = mesurer(vrai, Trieur().probabilites(annonces), entree)
    print(f"F1 moyen : {mesure['f1_moyen']:.3f}\nMarchés informatiques qui disparaissent : {mesure['marches_perdus']}"
          f"\nAnnonces qui passent l'entrée : {mesure['passent_l_entree']} sur {len(annonces)}", flush=True)
    if raisons := juger(mesure, REGLES["controle"]):
        sys.exit("BLOQUÉ : le tri est devenu moins bon.\n- " + "\n- ".join(raisons))
    print("Le tri est au moins aussi bon que prévu.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
