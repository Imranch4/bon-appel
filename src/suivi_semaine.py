"""Suivi de chaque semaine : les annonces et les réponses du modèle ressemblent-elles encore à d'habitude ?

Il compare les 4 dernières semaines complètes à la référence. Il ne dit pas si les réponses sont justes : il faudrait
de nouvelles étiquettes. Il prévient quand quelque chose change, pour aller regarder.

Usage : python src/suivi_semaine.py              (les 4 dernières semaines ; code de sortie 1 en cas d'alerte)
        python src/suivi_semaine.py 2026-11-30   (comme si l'on était ce jour-là)
"""
import json
import os
import sys
from collections import Counter
from datetime import date, timedelta
from math import sqrt

from journee import avis_du_matin
from liste import aujourd_hui
from regles import CATEGORIES, RACINE, REGLES
from trieur import Trieur, niveau

SUIVI = REGLES["suivi"]
REFERENCE = RACINE / "docs" / "resultats" / "12_suivi.json"
# Chaque part est un nombre divisé par un autre.
PARTS = {"entree": ("gardees", "avis"), **{c: (c, "gardees") for c in CATEGORIES}, "confiance_basse": ("confiance_basse", "notees"),
         "sans_description": ("sans_description", "gardees"), "sans_cpv": ("sans_cpv", "gardees")}
NOMS = {"entree": "Avis qui passent l'entrée", **CATEGORIES, "confiance_basse": "Confiance basse",
        "sans_description": "Sans description", "sans_cpv": "Sans code CPV"}


def compter(avis: list[dict], trieur: Trieur) -> Counter:
    """Résume une semaine en quelques nombres."""
    gardees = [a for a in avis if a["gardee"]]
    reponses = trieur.ranger(gardees)
    return Counter(avis=len(avis), gardees=len(gardees), notees=len(gardees), confiance_basse=sum(niveau(x) == "basse" for _, x in reponses),
                   sans_description=sum(not a["description"].strip() for a in gardees), sans_cpv=sum(not a["cpv"] for a in gardees),
                   **Counter(c for c, _ in reponses))


def comparer(semaines: list[Counter], reference: dict[str, float]) -> list[dict]:
    """Une ligne par part : valeur, zone habituelle et alerte éventuelle."""
    total, lignes = sum(semaines, Counter()), []
    for nom, (haut, bas) in PARTS.items():
        p, n = reference[nom], total[bas]
        # Avec n annonces, le hasard seul fait bouger une part d'environ un écart-type.
        marge = SUIVI["ecarts_types"] * sqrt(p * (1 - p) / n) if n else 0
        part = total[haut] / n if n else 0
        lignes.append({"nom": nom, "part": part, "reference": p, "zone": (max(0, p - marge), min(1, p + marge)),
                       "alerte": n == 0 or abs(part - p) > marge})
    return lignes


def semaines_vides(semaines: list[Counter]) -> int:
    return sum(s["avis"] < SUIVI["avis_minimum"] for s in semaines)


def rapport(debut: date, semaines: list[Counter], lignes: list[dict]) -> str:
    """Le tableau montré sur GitHub."""
    total, fin = sum(semaines, Counter()), debut + timedelta(weeks=len(semaines), days=-1)
    alertes = [NOMS[l["nom"]] for l in lignes if l["alerte"]] + (["Trop peu d'avis"] if semaines_vides(semaines) else [])
    pourcent = lambda x: f"{100 * x:.1f} %".replace(".", ",")
    return "\n".join([
        f"## Suivi du {debut:%d/%m/%Y} au {fin:%d/%m/%Y}", "",
        f"**Alerte : {', '.join(alertes)}.** Que faire : docs/12_qualite.md." if alertes else "**Rien d'inhabituel.**", "",
        f"{total['avis']} avis de marché lus, {total['gardees']} passent l'entrée. Avis par semaine : {', '.join(str(s['avis']) for s in semaines)}.", "",
        "| Part | 4 dernières semaines | Référence | Zone habituelle | |", "|---|---|---|---|---|",
        *(f"| {NOMS[l['nom']]} | {pourcent(l['part'])} | {pourcent(l['reference'])} | {pourcent(l['zone'][0])} à {pourcent(l['zone'][1])} | "
          f"{'**alerte**' if l['alerte'] else 'normal'} |" for l in lignes)])


def main() -> None:
    jour = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else aujourd_hui()
    debut = jour - timedelta(days=jour.weekday(), weeks=SUIVI["semaines"])
    trieur, semaines = Trieur(), []
    for n in range(SUIVI["semaines"]):
        lundi = debut + timedelta(weeks=n)
        semaines.append(compter(avis_du_matin(lundi + timedelta(days=6), depuis=lundi), trieur))
    lignes = comparer(semaines, json.loads(REFERENCE.read_text(encoding="utf-8"))["reference"])
    texte = rapport(debut, semaines, lignes)
    print(texte)
    if resume := os.environ.get("GITHUB_STEP_SUMMARY"):  # la page du passage, sur GitHub
        with open(resume, "a", encoding="utf-8") as f:
            f.write(texte + "\n")
    sys.exit(1 if semaines_vides(semaines) or any(l["alerte"] for l in lignes) else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
