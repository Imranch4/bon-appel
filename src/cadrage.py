"""Vérifie que les règles du cahier des charges sont réalistes, avant tout modèle.

Usage : python src/cadrage.py   (après src/telecharger_echantillon.py)
Résultat : docs/resultats/03_cadrage.json
"""
import json
import sys

import numpy as np
from sklearn.metrics import f1_score

from faisabilite import RESULTATS, charger, former_groupes, lignes, premieres_parutions
from regles import REGLES

# Composition SUPPOSÉE des 300 annonces : elle vient de l'essai de tirage et des titres lus.
# La vraie composition sera connue après l'annotation.
COMPOSITION = {"data_ia": 27, "logiciel": 85, "infrastructure": 65, "cybersecurite": 22, "conseil": 20,
               "hors_sujet": 81}
SIMULATIONS = 1500


def nouveaux_marches(base) -> int:
    """Marchés avec un mot-clé informatique, vus pour la première fois pendant la période de test."""
    fiches = lignes(base, "select idweb, objet, nomacheteur, contractfolderid, annonce_lie, dateparution from fiches")
    groupes = former_groupes(fiches)
    debut, fin = REGLES["periodes"]["test"]
    premiere = premieres_parutions(fiches, groupes)
    informatiques = {groupes[a["idweb"]] for a in lignes(base, "select idweb from avis where mot_cle")}
    return sum(debut <= premiere[g] < fin for g in informatiques)


def precision_attendue(justesse: float, hasard: np.random.Generator) -> dict:
    """Écarts dus au seul hasard, quand deux modèles inventés ont la même justesse.

    La moitié du temps, les deux modèles donnent la même réponse : ils butent
    souvent sur les mêmes annonces.
    """
    vrai = np.repeat(np.arange(len(COMPOSITION)), list(COMPOSITION.values()))

    def reponses() -> np.ndarray:
        fausse = (vrai + hasard.integers(1, len(COMPOSITION), len(vrai))) % len(COMPOSITION)
        return np.where(hasard.random(len(vrai)) < justesse, vrai, fausse)

    notes, ecarts, rappels = [], [], []
    for _ in range(SIMULATIONS):
        a = reponses()
        b = np.where(hasard.random(len(vrai)) < 0.5, a, reponses())
        note = f1_score(vrai, a, average="macro")
        notes.append(note)
        ecarts.append(f1_score(vrai, b, average="macro") - note)
        rappels.append((a[vrai == 0] == 0).mean())
    marge = lambda valeurs: round(1.96 * float(np.std(valeurs)), 3)
    return {"justesse": justesse, "f1_moyen": round(float(np.mean(notes)), 3), "marge_f1": marge(notes),
            "marge_ecart_deux_modeles": marge(ecarts), "marge_rappel_data_ia": marge(rappels)}


def main() -> None:
    hasard = np.random.default_rng(0)  # même tirage à chaque lancement
    resultat = {
        "nouveaux_marches_avec_mot_cle_pendant_le_test": nouveaux_marches(charger()),
        "composition_supposee": COMPOSITION,
        "precision_attendue": [precision_attendue(j, hasard) for j in (0.7, 0.8, 0.9)],
    }
    (RESULTATS / "03_cadrage.json").write_text(
        json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resultat, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
