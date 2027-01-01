"""Entraîne TF-IDF et la régression logistique sur les 2 500 annonces étiquetées par le grand modèle.

1. Chaque réglage est noté par validation croisée, sur les mêmes parties que les petits modèles.
2. Le meilleur apprend sur les 2 500 annonces.
3. Il répond au petit lot, qui sert de contrôle et n'a servi à aucun choix.

Usage : python src/entrainer_tfidf.py   (environ 2 minutes)
Résultats : docs/resultats/08_tfidf.json, modeles/tfidf.joblib et mlflow.db
"""
import json
import sys
from itertools import groupby

import joblib
import numpy as np
from joblib import Parallel, delayed
from sklearn.model_selection import ParameterGrid, StratifiedKFold

from annotation import lire_lot, lire_reponses
from faisabilite import RACINE, RESULTATS
from mots_cles import classer, lire_regle, preparer
from notes import CODES, afficher, en_nombres, f1_moyen, f1_par_categorie, noter, petit_lot
from regles import REGLES
from tfidf import COEURS, GRILLE, decrire, modele

MODELES = RACINE / "modeles"
BASE = RACINE / "mlflow.db"
# Avec plus d'annonces, le modèle peut être moins prudent : un alpha plus petit est essayé en plus.
GRILLE_LARGE = [{**g, "regression__alpha": [*g["regression__alpha"], 0.01]} for g in GRILLE]


def entrainement() -> tuple[list[dict], np.ndarray, np.ndarray]:
    """Annonces, étiquettes du grand modèle, et partie (0, 1 ou 2) où chaque annonce est cachée."""
    annonces, reponses = lire_lot("entrainement"), lire_reponses("entrainement", "grand_modele")
    if not annonces or set(reponses) != {a["idweb"] for a in annonces}:
        raise SystemExit("Il manque des étiquettes d'entraînement : python src/ranger_etiquettes.py <zip>")
    vrai = en_nombres([reponses[a["idweb"]]["categorie"] for a in annonces])
    return annonces, vrai, parties(vrai)


def parties(vrai: np.ndarray) -> np.ndarray:
    """Partage les annonces en gardant la même part de chaque catégorie. Toujours le même partage."""
    numero = np.empty(len(vrai), dtype=int)
    decoupage = StratifiedKFold(REGLES["petit_modele"]["parties"], shuffle=True, random_state=0)
    for n, (_, cachees) in enumerate(decoupage.split(vrai, vrai)):
        numero[cachees] = n
    return numero


def essayer(reglages: list[dict], annonces: list[dict], vrai: np.ndarray, cacher: np.ndarray) -> list[np.ndarray]:
    """Réponses pour les annonces cachées, après apprentissage sur toutes les autres.

    Les réglages reçus ne diffèrent que par alpha : le texte est transformé en nombres une seule fois.
    """
    textes = modele().set_params(**reglages[0])[:-1]
    x = textes.fit_transform([a for a, c in zip(annonces, cacher) if not c])
    x_cache = textes.transform([a for a, c in zip(annonces, cacher) if c])
    return [modele().set_params(**r)[-1].fit(x, vrai[~cacher]).predict(x_cache) for r in reglages]


def main() -> None:
    annonces, vrai, partie = entrainement()
    grille = sorted(ParameterGrid(GRILLE_LARGE), key=decrire)
    groupes = [list(g) for _, g in groupby(range(len(grille)), key=lambda k: decrire(grille[k]).split(", alpha")[0])]
    taches = [(g, n) for g in groupes for n in range(partie.max() + 1)]
    sorties = Parallel(n_jobs=COEURS)(
        delayed(essayer)([grille[k] for k in g], annonces, vrai, partie == n) for g, n in taches)
    series = np.empty((len(grille), len(vrai)), dtype=int)
    for (g, n), reponses in zip(taches, sorties):
        for k, predit in zip(g, reponses):
            series[k, partie == n] = predit
    f1 = [f1_moyen(vrai, [s]) for s in series]
    meilleur = int(np.argmax(f1))

    final = modele().set_params(**grille[meilleur]).fit(annonces, vrai)
    MODELES.mkdir(exist_ok=True)
    joblib.dump(final, MODELES / "tfidf.joblib")
    controle, bonnes, origines, poids = petit_lot()
    note_controle = noter(bonnes, [final.predict(controle)], origines, poids)

    # La règle par mots-clés n'a rien appris de ces annonces : elle sert de repère.
    prete = preparer(lire_regle())
    regle = en_nombres([classer(a, prete)[0] for a in annonces])
    resultat = {
        "annonces": len(vrai), "etiquetees_par": REGLES["grand_modele"]["nom"], "parties": REGLES["petit_modele"]["parties"],
        "essais": {decrire(g): round(f, 3) for g, f in sorted(zip(grille, f1), key=lambda x: -x[1])},
        "reglage_retenu": decrire(grille[meilleur]),
        "validation_croisee": {"f1_moyen": round(f1[meilleur], 3), "f1_par_categorie": dict(
            zip(CODES, f1_par_categorie(vrai, series[meilleur]).round(3).tolist()))},
        "regle_par_mots_cles": {"f1_moyen": round(f1_moyen(vrai, [regle]), 3), "f1_par_categorie": dict(
            zip(CODES, f1_par_categorie(vrai, regle).round(3).tolist()))},
        "petit_lot": note_controle,
    }
    (RESULTATS / "08_tfidf.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Réponses gardées sur le PC, pour les comparer à celles du petit modèle.
    np.savez(MODELES / "tfidf_validation.npz", idweb=[a["idweb"] for a in annonces], predit=series[meilleur])

    from suivi import noter_essais  # chargé ici : MLflow n'est pas installé sur GitHub Actions
    noter_essais(BASE, [{
        "nom": f"TF-IDF, {decrire(g)}", "etiquettes": {"methode": "tfidf"},
        "reglages": {"methode": "TF-IDF", "reglage": decrire(g), "parties": resultat["parties"]},
        "notes": {"f1_moyen": f, **{f"f1_{c}": x for c, x in zip(CODES, f1_par_categorie(vrai, serie))}},
    } for g, f, serie in zip(grille, f1, series)])
    print(f"Sur les {len(vrai)} annonces, F1 moyen de chaque réglage :")
    for nom, f in resultat["essais"].items():
        print(f"  {f:.3f}  {nom}")
    print(f"Règle par mots-clés sur les mêmes annonces : {resultat['regle_par_mots_cles']['f1_moyen']:.3f}")
    print(resultat["validation_croisee"]["f1_par_categorie"])
    afficher("TF-IDF entraîné sur tout, contrôle sur le petit lot", note_controle)


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
