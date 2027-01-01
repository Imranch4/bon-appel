"""Note une méthode de tri : F1, marchés « Data et IA » manqués, précision de la liste, fourchettes.

Les mêmes calculs servent pour toutes les méthodes, sur le petit lot puis sur le test.
"""
import csv

import numpy as np

from annotation import ANNOTATION, CATEGORIES, lire_lot, lire_reponses
from regles import REGLES

CODES = list(CATEGORIES)
HORS_SUJET = CODES.index("hors_sujet")


def en_nombres(reponses: list[str]) -> np.ndarray:
    return np.array([CODES.index(r) for r in reponses])


def f1_par_categorie(vrai: np.ndarray, predit: np.ndarray, poids: np.ndarray | None = None) -> np.ndarray:
    """F1 de chaque catégorie, écrit sans bibliothèque pour pouvoir l'expliquer.

    F1 = 2 x bonnes réponses / (annonces de la catégorie + annonces rangées dans la catégorie).
    """
    poids = np.ones(len(vrai)) if poids is None else poids
    compte = lambda x, p: np.bincount(x, weights=p, minlength=len(CODES))
    juste = vrai == predit
    total = compte(vrai, poids) + compte(predit, poids)
    return np.divide(2 * compte(vrai[juste], poids[juste]), total, out=np.zeros(len(CODES)), where=total > 0)


def part(condition: np.ndarray, parmi: np.ndarray, poids: np.ndarray | None = None) -> float:
    """Part des annonces qui remplissent la condition, parmi celles choisies."""
    poids = np.ones(len(parmi)) if poids is None else poids
    total = poids[parmi].sum()
    return float(poids[parmi & condition].sum() / total) if total else float("nan")


def fourchette(calcul, n: int, tirages: int = 2000) -> tuple[float, float]:
    """Intervalle de confiance : on retire au sort les annonces, avec remise, et on refait le calcul."""
    hasard, niveau = np.random.default_rng(0), REGLES["jugement"]["confiance"]
    valeurs = [calcul(hasard.integers(0, n, n)) for _ in range(tirages)]
    bas, haut = np.nanquantile(valeurs, [(1 - niveau) / 2, (1 + niveau) / 2])
    return float(bas), float(haut)


def f1_moyen(vrai: np.ndarray, series: list[np.ndarray], i=slice(None)) -> float:
    """F1 moyen des six catégories. Une méthode essayée plusieurs fois a plusieurs séries : on fait la moyenne."""
    return float(np.mean([f1_par_categorie(vrai[i], s[i]).mean() for s in series]))


def noter(vrai: np.ndarray, series: list[np.ndarray], origines: np.ndarray, poids: np.ndarray) -> dict:
    """Toutes les notes d'une méthode. `poids` et `origines` viennent du tirage du lot."""
    moyenne = lambda f: round(float(np.mean([f(s) for s in series])), 3)
    informatique, entree = vrai != HORS_SUJET, origines != "hors_entree"
    return {
        "f1_moyen": round(f1_moyen(vrai, series), 3),
        "fourchette_f1": [round(x, 3) for x in fourchette(lambda i: f1_moyen(vrai, series, i), len(vrai))],
        "f1_par_categorie": {c: moyenne(lambda s: f1_par_categorie(vrai, s)[k]) for k, c in enumerate(CODES)},
        "rappel_data_ia": moyenne(lambda s: part(s == CODES.index("data_ia"), vrai == CODES.index("data_ia"))),
        "precision_de_la_liste": moyenne(lambda s: part(informatique, s != HORS_SUJET)),
        "informatiques_trouvees": moyenne(lambda s: part(s != HORS_SUJET, informatique)),
        # La vraie matinée : seules les annonces de l'entrée arrivent à l'outil, avec leur poids.
        "matinee": {
            "precision_sans_tri": round(part(informatique, entree, poids), 3),
            "precision_de_la_liste": moyenne(lambda s: part(informatique, entree & (s != HORS_SUJET), poids)),
            "informatiques_trouvees": moyenne(lambda s: part(s != HORS_SUJET, entree & informatique, poids)),
        },
    }


def ecart(vrai: np.ndarray, a: list[np.ndarray], b: list[np.ndarray]) -> tuple[float, float, float]:
    """Écart de F1 moyen « A moins B » sur les mêmes annonces, avec sa fourchette."""
    calcul = lambda i=slice(None): f1_moyen(vrai, a, i) - f1_moyen(vrai, b, i)
    return (calcul(), *fourchette(calcul, len(vrai)))


def petit_lot() -> tuple[list[dict], np.ndarray, np.ndarray, np.ndarray]:
    """Annonces, bonnes réponses, origines et poids du petit lot, dans le même ordre."""
    annonces = lire_lot("petit_lot")
    reponses = lire_reponses("petit_lot", REGLES["accord"]["petit_lot_etiquete_par"])
    with open(ANNOTATION / "petit_lot_origine.csv", encoding="utf-8", newline="") as f:
        tirage = {l["idweb"]: l for l in csv.DictReader(f)}
    ids = [a["idweb"] for a in annonces]
    return (annonces, en_nombres([reponses[i]["categorie"] for i in ids]),
            np.array([tirage[i]["origine"] for i in ids]), np.array([float(tirage[i]["poids"]) for i in ids]))


def afficher(nom: str, r: dict) -> None:
    bas, haut = r["fourchette_f1"]
    pourcent = lambda x: "aucune" if np.isnan(x) else f"{x:.0%}"  # une liste vide n'a pas de précision
    print(f"\n{nom}\nF1 moyen : {r['f1_moyen']:.2f} (entre {bas:.2f} et {haut:.2f})")
    for code, f1 in r["f1_par_categorie"].items():
        print(f"  {CATEGORIES[code]:<26} {f1:.2f}")
    print(f"« Data et IA » trouvées : {pourcent(r['rappel_data_ia'])}. Précision de la liste : {pourcent(r['precision_de_la_liste'])}. "
          f"Informatiques trouvées : {pourcent(r['informatiques_trouvees'])}")
    m = r["matinee"]
    print(f"Vraie matinée : {pourcent(m['precision_de_la_liste'])} de la liste est informatique "
          f"({pourcent(m['precision_sans_tri'])} sans tri), {pourcent(m['informatiques_trouvees'])} des marchés sont gardés")
