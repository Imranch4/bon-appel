"""Mesure l'accord entre deux personnes sur les annonces du test étiquetées par les deux.

Usage : python src/accord.py   (quand les deux ont fini)
Le kappa de Cohen retire l'accord dû à la chance : 0 pour la chance seule, 1 pour un accord parfait.
"""
import sys
from collections import Counter

import numpy as np

from annotation import CATEGORIES, lire_lot, lire_reponses
from regles import REGLES


def kappa(a: list[str], b: list[str]) -> float:
    """Kappa de Cohen, écrit sans bibliothèque pour pouvoir l'expliquer."""
    n = len(a)
    observe = sum(x == y for x, y in zip(a, b)) / n
    # Accord attendu si chacun répondait au hasard, avec ses propres habitudes.
    part_a, part_b = Counter(a), Counter(b)
    chance = sum(part_a[c] * part_b[c] for c in part_a) / n**2
    return 1.0 if chance == 1 else (observe - chance) / (1 - chance)


def fourchette(a: list[str], b: list[str], tirages: int = 2000) -> tuple[float, float]:
    """Intervalle de confiance : on retire au sort les annonces, avec remise, et on refait le calcul."""
    hasard, niveau = np.random.default_rng(0), REGLES["jugement"]["confiance"]
    valeurs = []
    for _ in range(tirages):
        i = hasard.integers(0, len(a), len(a))
        valeurs.append(kappa([a[k] for k in i], [b[k] for k in i]))
    bas, haut = np.quantile(valeurs, [(1 - niveau) / 2, (1 + niveau) / 2])
    return float(bas), float(haut)


def desaccords(a: list[str], b: list[str]) -> list[tuple[tuple[str, str], int]]:
    """Paires de catégories confondues, des plus fréquentes aux plus rares."""
    return Counter(tuple(sorted(p)) for p in zip(a, b) if p[0] != p[1]).most_common()


def main() -> None:
    annonces = [x["idweb"] for x in lire_lot("test", "personne_2")]
    une, deux = lire_reponses("test", "personne_1"), lire_reponses("test", "personne_2")
    manquantes = sum(i not in une or i not in deux for i in annonces)
    if not annonces or manquantes:
        sys.exit(f"Il manque des réponses : {manquantes} sur {len(annonces)}." if annonces else "Ce lot n'est pas tiré.")
    a, b = [une[i]["categorie"] for i in annonces], [deux[i]["categorie"] for i in annonces]
    k, (bas, haut) = kappa(a, b), fourchette(a, b)
    print(f"{len(a)} annonces, {sum(x == y for x, y in zip(a, b))} réponses identiques")
    print(f"Kappa : {k:.2f} (entre {bas:.2f} et {haut:.2f}). Visé : {REGLES['accord']['kappa_vise']:.2f}, "
          f"minimum : {REGLES['accord']['kappa_minimum']:.2f}")
    for (x, y), n in desaccords(a, b):
        print(f"- {CATEGORIES[x]} / {CATEGORIES[y]} : {n}")


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
