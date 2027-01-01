"""Méthode statistique classique : TF-IDF et régression logistique, notée sur le petit lot.

TF-IDF donne un poids à chaque mot : fort s'il est fréquent dans l'annonce et rare dans les autres.
La régression logistique apprend quels mots annoncent quelle catégorie.

Validation croisée : on cache un cinquième des annonces, on apprend sur le reste, on note les cachées,
et on recommence jusqu'à ce que chaque annonce ait été cachée une fois. Les réglages sont choisis à
l'intérieur de chaque partie d'apprentissage : les annonces cachées ne servent jamais à choisir.

Usage : python src/tfidf.py   (environ 1 minute)
Résultat : docs/resultats/06_tfidf.json
"""
import json
import sys
from collections import Counter

import numpy as np
from joblib import Parallel, delayed
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer

from faisabilite import RESULTATS
from trieur import joindre

COEURS = 6  # la moitié du PC, pour qu'il reste utilisable
REPETITIONS = 3  # la validation croisée est refaite avec d'autres découpages
TAILLES = (40, 80, 120)  # annonces d'apprentissage, pour voir si en avoir plus aide
DECOUPAGES = {
    "mots": {"analyzer": "word", "ngram_range": (1, 1)},
    "mots et paires de mots": {"analyzer": "word", "ngram_range": (1, 2)},
    "morceaux de 3 à 5 lettres": {"analyzer": "char_wb", "ngram_range": (3, 5)},
}
# alpha : plus il est grand, plus le modèle reste prudent et évite d'apprendre par cœur.
GRILLE = [{"joindre__kw_args": [{"fois": 1}, {"fois": 3}], "regression__alpha": [10, 1, 0.1],
           **{f"tfidf__{k}": [v] for k, v in d.items()}} for d in DECOUPAGES.values()]


def modele() -> Pipeline:
    return Pipeline([
        ("joindre", FunctionTransformer(joindre)),
        ("tfidf", TfidfVectorizer(min_df=2, sublinear_tf=True)),  # min_df=2 : un mot vu une seule fois est ignoré
        # « balanced » : une catégorie rare compte autant qu'une catégorie fréquente.
        ("regression", LogisticRegression(class_weight="balanced", max_iter=3000)),
    ])


def recherche(graine: int, coeurs: int = 1) -> GridSearchCV:
    """Essaie tous les réglages de la grille par une validation croisée, et garde le meilleur."""
    return GridSearchCV(modele(), GRILLE, scoring="f1_macro", n_jobs=coeurs,
                        cv=StratifiedKFold(4, shuffle=True, random_state=graine))


def decrire(reglage: dict) -> str:
    decoupage = next(n for n, d in DECOUPAGES.items() if d["analyzer"] == reglage["tfidf__analyzer"]
                     and d["ngram_range"] == tuple(reglage["tfidf__ngram_range"]))
    return f"{decoupage}, titre compté {reglage['joindre__kw_args']['fois']} fois, alpha = {reglage['regression__alpha']}"


def une_partie(annonces: list[dict], vrai: np.ndarray, apprendre: np.ndarray, cacher: np.ndarray, graine: int,
               reglage: dict | None = None, taille: int | None = None) -> tuple[np.ndarray, str]:
    """Apprend sur une partie des annonces et répond pour les annonces cachées."""
    if taille:
        apprendre, _ = train_test_split(apprendre, train_size=taille, stratify=vrai[apprendre], random_state=graine)
    outil = modele().set_params(**reglage) if reglage else recherche(graine)
    outil.fit([annonces[i] for i in apprendre], vrai[apprendre])
    return outil.predict([annonces[i] for i in cacher]), decrire(reglage or outil.best_params_)


def validation_croisee(annonces: list[dict], vrai: np.ndarray, coeurs: int = COEURS, **options) -> tuple[list[np.ndarray], Counter]:
    """Réponses données à des annonces jamais vues pendant l'apprentissage, une série par répétition."""
    parties = [(graine, *partie) for graine in range(REPETITIONS)
               for partie in StratifiedKFold(5, shuffle=True, random_state=graine).split(annonces, vrai)]
    resultats = Parallel(n_jobs=coeurs)(delayed(une_partie)(annonces, vrai, apprendre, cacher, graine, **options)
                                        for graine, apprendre, cacher in parties)
    series = [np.empty_like(vrai) for _ in range(REPETITIONS)]
    for (graine, _, cacher), (predit, _) in zip(parties, resultats):
        series[graine][cacher] = predit
    return series, Counter(reglage for _, reglage in resultats)


def main() -> None:
    from annotation import ANNOTATION
    from notes import CODES, afficher, f1_moyen, noter, petit_lot

    annonces, vrai, origines, poids = petit_lot()
    toujours = [np.full_like(vrai, CODES.index("hors_sujet"))]
    series, choisis = validation_croisee(annonces, vrai)
    final = recherche(0, COEURS).fit(annonces, vrai)
    progres = {n: f1_moyen(vrai, validation_croisee(annonces, vrai, reglage=final.best_params_, taille=n)[0])
               for n in TAILLES[:-1]}
    progres[TAILLES[-1]] = f1_moyen(vrai, validation_croisee(annonces, vrai, reglage=final.best_params_)[0])
    resultat = {
        "annonces": len(vrai), "etiquetees_par": "modele", "repetitions": REPETITIONS,
        "toujours_hors_sujet": noter(vrai, toujours, origines, poids)["f1_moyen"],
        "tfidf": noter(vrai, series, origines, poids),
        "f1_de_chaque_repetition": [noter(vrai, [s], origines, poids)["f1_moyen"] for s in series],
        "reglage_retenu": decrire(final.best_params_),
        "reglages_choisis_pendant_la_validation": dict(choisis.most_common()),
        "f1_selon_le_nombre_d_annonces": {n: round(f1, 3) for n, f1 in progres.items()},
    }
    (RESULTATS / "06_tfidf.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Réponses gardées sur le PC, pour comparer plus tard avec la règle par mots-clés.
    (ANNOTATION / "petit_lot_tfidf.json").write_text(json.dumps(
        {a["idweb"]: [CODES[s[i]] for s in series] for i, a in enumerate(annonces)}), encoding="utf-8")
    print(f"Toujours répondre « hors sujet » : F1 moyen {resultat['toujours_hors_sujet']:.2f}")
    afficher("TF-IDF et régression logistique", resultat["tfidf"])
    print(f"\nChaque répétition : {resultat['f1_de_chaque_repetition']}\nRéglage retenu : {resultat['reglage_retenu']}")
    print(f"Réglages choisis : {resultat['reglages_choisis_pendant_la_validation']}")
    print(f"F1 moyen selon le nombre d'annonces apprises : {resultat['f1_selon_le_nombre_d_annonces']}")


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
