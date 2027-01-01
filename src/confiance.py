"""Choisit le seuil « à vérifier » et mesure si la confiance affichée dit vrai.

La confiance est la probabilité que TF-IDF donne à sa réponse. Elle est mesurée par validation croisée sur les
annonces d'entraînement qui passent l'entrée : chacune est rangée par un modèle qui ne l'a jamais vue.
Le petit lot et le test servent seulement à contrôler le seuil, une fois choisi.

Usage : python src/confiance.py   (moins d'une minute)
Résultat : docs/resultats/10_confiance.json
"""
import json
import sys

import numpy as np
from joblib import Parallel, delayed

from annotation import lire_lot, lire_reponses
from entrainer_tfidf import entrainement
from evaluer import lire_origines
from faisabilite import RESULTATS
from notes import HORS_SUJET, en_nombres, part
from regles import REGLES
from tfidf import modele
from trieur import Trieur, niveau

APPLICATION = REGLES["application"]
REGLAGE = {"joindre__kw_args": {"fois": 1}, "regression__alpha": 0.1, "tfidf__analyzer": "char_wb", "tfidf__ngram_range": (3, 5)}


def apprendre_et_repondre(annonces: list[dict], vrai: np.ndarray, cacher: np.ndarray) -> np.ndarray:
    outil = modele().set_params(**REGLAGE).fit([a for a, c in zip(annonces, cacher) if not c], vrai[~cacher])
    return outil.predict_proba([a for a, c in zip(annonces, cacher) if c])


def choisir_seuil(vrai: np.ndarray, p: np.ndarray) -> float:
    """Le plus petit seuil qui montre assez de marchés informatiques rangés « hors sujet » à tort."""
    caches = np.sort(p.max(1)[(p.argmax(1) == HORS_SUJET) & (vrai != HORS_SUJET)])
    a_montrer = int(np.ceil(APPLICATION["part_des_caches_a_montrer"] * len(caches)))
    return float(np.ceil(caches[a_montrer - 1] * 100 + 1e-9) / 100)  # arrondi au centième du dessus


def decrire(vrai: np.ndarray, p: np.ndarray, poids: np.ndarray, seuil: float) -> dict:
    """Ce que voit un lecteur : exactitude par niveau, et contenu de la section « à vérifier »."""
    reponse, confiance = p.argmax(1), p.max(1)
    niveaux, informatique = np.array([niveau(c) for c in confiance]), vrai != HORS_SUJET
    ecartee, peu_sure = reponse == HORS_SUJET, confiance < seuil
    return {
        "annonces": len(vrai),
        "niveaux": {n: {"annonces": int((niveaux == n).sum()), "part_des_annonces": round(part(niveaux == n, np.ones_like(ecartee), poids), 3),
                        "reponses_justes": round(part(reponse == vrai, niveaux == n, poids), 3)} for n in ("haute", "moyenne", "basse")},
        "marches_caches_a_tort": int((ecartee & informatique).sum()),
        "dont_montres_a_verifier": int((ecartee & informatique & peu_sure).sum()),
        "part_des_annonces_a_verifier": round(part(ecartee & peu_sure, np.ones_like(ecartee), poids), 3),
        "a_verifier_vraiment_informatiques": round(part(informatique, ecartee & peu_sure, poids), 3)}


def main() -> None:
    annonces, vrai, partie = entrainement()
    p = np.empty((len(vrai), vrai.max() + 1))
    numeros = range(partie.max() + 1)
    for n, sortie in zip(numeros, Parallel(n_jobs=3)(delayed(apprendre_et_repondre)(annonces, vrai, partie == n) for n in numeros)):
        p[partie == n] = sortie

    def entree(lot: str, liste: list[dict]) -> tuple[np.ndarray, np.ndarray]:
        """Seules les annonces qui passent l'entrée arrivent dans l'application."""
        origines = lire_origines(lot)
        lignes = [origines[a["idweb"]] for a in liste]
        return np.array([l["origine"] != "hors_entree" for l in lignes]), np.array([float(l["poids"]) for l in lignes])

    garde, poids = entree("entrainement", annonces)
    seuil = choisir_seuil(vrai[garde], p[garde])
    resultat = {"seuil_a_verifier": seuil, "validation_croisee": decrire(vrai[garde], p[garde], poids[garde], seuil)}
    trieur = Trieur()
    for lot, qui in (("petit_lot", REGLES["accord"]["petit_lot_etiquete_par"]), ("test", "jury")):
        liste, reponses = lire_lot(lot), lire_reponses(lot, qui)
        garde, poids = entree(lot, liste)
        bonnes = en_nombres([reponses[a["idweb"]]["categorie"] for a in liste])
        resultat[lot] = decrire(bonnes[garde], trieur.probabilites(liste)[garde], poids[garde], seuil)
    texte = json.dumps(resultat, ensure_ascii=False, indent=2)
    (RESULTATS / "10_confiance.json").write_text(texte + "\n", encoding="utf-8")
    print(texte)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
