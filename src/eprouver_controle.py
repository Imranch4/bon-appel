"""Fixe les limites du contrôle qualité, puis vérifie qu'il voit de vraies dégradations.

1. 20 modèles aussi bons (même réglage, neuf annonces sur dix) donnent les limites.
2. Des modèles et des programmes abîmés exprès passent devant le contrôle : il devrait les bloquer.

Usage : python src/eprouver_controle.py   (environ deux minutes)
Résultats : config/petit_lot.csv et docs/resultats/12_controle.json ; les limites sont à recopier dans config/regles.toml
"""
import csv
import json
import sys

import numpy as np
from joblib import Parallel, delayed

from annotation import lire_lot, lire_reponses
from confiance import REGLAGE
from controle_qualite import LOT, juger, mesurer
from entrainer_tfidf import entrainement
from evaluer import lire_origines
from faisabilite import RESULTATS
from notes import CODES, en_nombres
from regles import REGLES
from tfidf import COEURS, modele
from trieur import Trieur

AUSSI_BONS, ABIMES = 20, 5  # nombre de tirages au sort


def apprendre(annonces, vrai, petit_lot, graine: int, part: float = 1, etiquettes_fausses: float = 0) -> np.ndarray:
    """Probabilités sur le petit lot d'un modèle appris sur une partie des annonces, avec des étiquettes tirées au hasard."""
    hasard = np.random.default_rng(graine)
    choix = hasard.permutation(len(vrai))[:round(part * len(vrai))]
    y = vrai[choix].copy()
    fausses = hasard.random(len(y)) < etiquettes_fausses
    y[fausses] = hasard.integers(0, len(CODES), fausses.sum())
    return modele().set_params(**REGLAGE).fit([annonces[i] for i in choix], y).predict_proba(petit_lot)


def pannes(lot: list[dict]) -> dict[str, np.ndarray]:
    """Erreurs de programmation possibles, avec le bon modèle."""
    trieur = Trieur()
    vide = lambda case: trieur.probabilites([a | {case: ""} for a in lot])
    brut = trieur.compteur.transform([f"{a['objet']} {a['description']}" for a in lot]) @ trieur.coefficients.T + trieur.constantes
    brut = np.exp(brut - brut.max(1, keepdims=True))
    return {"Descriptions oubliées": vide("description"), "Titres oubliés": vide("objet"),
            "Accents et majuscules laissés": brut / brut.sum(1, keepdims=True),
            "Catégories décalées d'une case": np.roll(trieur.probabilites(lot), 1, axis=1)}


def main() -> None:
    lot, reponses, origines = lire_lot("petit_lot"), lire_reponses("petit_lot", REGLES["accord"]["petit_lot_etiquete_par"]), lire_origines("petit_lot")
    attendu = {a["idweb"]: reponses[a["idweb"]]["categorie"] for a in lot}
    with open(LOT, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([("idweb", "categorie"), *attendu.items()])
    vrai, entree = en_nombres(list(attendu.values())), np.array([origines[i]["origine"] != "hors_entree" for i in attendu])
    actuel = mesurer(vrai, Trieur().probabilites(lot), entree)

    annonces, y, _ = entrainement()
    essais = {"Modèles aussi bons, 9 annonces sur 10": (AUSSI_BONS, {"part": 0.9}),
              "Appris sur la moitié des annonces": (ABIMES, {"part": 0.5}), "Appris sur un quart des annonces": (ABIMES, {"part": 0.25}),
              "Appris sur une annonce sur dix": (ABIMES, {"part": 0.1}),
              "Une étiquette sur cinq tirée au hasard": (ABIMES, {"etiquettes_fausses": 0.2}),
              "Deux étiquettes sur cinq tirées au hasard": (ABIMES, {"etiquettes_fausses": 0.4})}
    taches = [(nom, graine, reglage) for nom, (n, reglage) in essais.items() for graine in range(n)]
    sorties = Parallel(n_jobs=COEURS)(delayed(apprendre)(annonces, y, lot, graine, **reglage) for _, graine, reglage in taches)
    mesures = {nom: [] for nom in essais}
    for (nom, _, _), p in zip(taches, sorties):
        mesures[nom].append(mesurer(vrai, p, entree))

    bons = mesures["Modèles aussi bons, 9 annonces sur 10"]
    a_passer = int(np.ceil(REGLES["controle"]["part_des_modeles_aussi_bons_a_laisser_passer"] * len(bons)))
    limites = {"f1_minimum": sorted((m["f1_moyen"] for m in bons), reverse=True)[a_passer - 1],
               "marches_perdus_maximum": sorted(m["marches_perdus"] for m in bons)[a_passer - 1],
               "passent_l_entree": actuel["passent_l_entree"]}
    mesures |= {nom: [mesurer(vrai, p, entree)] for nom, p in pannes(lot).items()}
    resume = {nom: {"essais": len(m), "bloques": sum(bool(juger(x, limites)) for x in m),
                    "f1_moyen": [min(x["f1_moyen"] for x in m), max(x["f1_moyen"] for x in m)],
                    "marches_perdus": [min(x["marches_perdus"] for x in m), max(x["marches_perdus"] for x in m)]} for nom, m in mesures.items()}
    texte = json.dumps({"actuel": actuel, "limites": limites, "essais": resume}, ensure_ascii=False, indent=2)
    (RESULTATS / "12_controle.json").write_text(texte + "\n", encoding="utf-8")
    print(texte)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
