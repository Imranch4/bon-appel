"""Prépare le modèle de l'application à partir de modeles/tfidf.joblib, le modèle noté au test final.

Usage : python src/publier_modele.py
Vérifie que le modèle est bien celui du test, puis que le nouveau fichier donne les mêmes probabilités.
"""
import hashlib
import sys

import joblib
import numpy as np

from annotation import lire_lot
from entrainer_tfidf import MODELES
from regles import REGLES
from trieur import FICHIER, Trieur

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    source = MODELES / "tfidf.joblib"
    if hashlib.sha256(source.read_bytes()).hexdigest() != REGLES["evaluation"]["empreintes"]["tfidf"]:
        sys.exit("Ce modèle n'est pas celui qui a été noté au test final.")
    modele = joblib.load(source)
    compteur, regression = modele["tfidf"], modele["regression"]
    attendu = {"analyzer": "char_wb", "ngram_range": (3, 5), "sublinear_tf": True}
    if {c: compteur.get_params()[c] for c in attendu} != attendu or modele["joindre"].kw_args != {"fois": 1}:
        sys.exit("Les réglages du modèle ont changé : src/trieur.py doit changer aussi.")
    np.savez_compressed(FICHIER, morceaux=np.array(compteur.get_feature_names_out(), dtype=str), idf=compteur.idf_,
                        coefficients=regression.coef_, constantes=regression.intercept_)
    annonces = lire_lot("petit_lot") + lire_lot("entrainement")
    ecart = np.abs(Trieur().probabilites(annonces) - modele.predict_proba(annonces)).max()
    if ecart > 1e-9:
        sys.exit(f"Le fichier publié ne donne pas les mêmes probabilités : écart de {ecart}")
    print(f"{FICHIER.name} : {FICHIER.stat().st_size / 1e6:.1f} Mo, mêmes probabilités sur {len(annonces)} annonces (écart {ecart:.0e})")
