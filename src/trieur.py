"""Range une annonce avec TF-IDF. C'est le modèle de l'application : il n'apprend rien ici.

Le fichier app/modele_tfidf.npz contient seulement des nombres et des morceaux de mots. Un fichier joblib,
lui, peut contenir un programme caché : il ne faut jamais en ouvrir un qui vient d'ailleurs.
"""
from pathlib import Path

import numpy as np

from contenu import normaliser
from regles import CATEGORIES, RACINE, REGLES

FICHIER = RACINE / "app" / "modele_tfidf.npz"
CODES = list(CATEGORIES)
APPLICATION = REGLES["application"]


def joindre(annonces: list[dict], fois: int = 1) -> list[str]:
    """Titre et description. Répéter le titre lui donne plus d'importance."""
    return [normaliser(f"{a['objet']} " * fois + a["description"]) for a in annonces]


def niveau(confiance: float) -> str:
    """Le mot affiché à la place du nombre."""
    if confiance >= APPLICATION["confiance_haute"]:
        return "haute"
    return "moyenne" if confiance >= APPLICATION["confiance_moyenne"] else "basse"


class Trieur:
    def __init__(self, fichier: Path = FICHIER):
        # Chargé ici : la page, quand elle passe par le service, n'a pas besoin de cette bibliothèque lourde.
        from sklearn.feature_extraction.text import TfidfVectorizer

        with np.load(fichier, allow_pickle=False) as m:  # refuse tout ce qui n'est pas un nombre ou un texte
            morceaux, idf, self.coefficients, self.constantes = (m[c] for c in ("morceaux", "idf", "coefficients", "constantes"))
        self.compteur = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True,
                                        vocabulary={str(mot): i for i, mot in enumerate(morceaux)})
        self.compteur.idf_ = idf

    def probabilites(self, annonces: list[dict]) -> np.ndarray:
        """Une ligne par annonce, une colonne par catégorie. Chaque ligne fait 1 en tout."""
        points = self.compteur.transform(joindre(annonces)) @ self.coefficients.T + self.constantes
        points = np.exp(points - points.max(axis=1, keepdims=True))  # softmax : transforme des points en probabilités
        return points / points.sum(axis=1, keepdims=True)

    def ranger(self, annonces: list[dict]) -> list[tuple[str, float]]:
        """(catégorie, confiance) de chaque annonce."""
        if not annonces:
            return []
        p = self.probabilites(annonces)
        return [(CODES[k], float(ligne[k])) for k, ligne in zip(p.argmax(axis=1), p)]
