"""Calcule la référence du suivi, puis le rejoue sur des semaines jamais regardées, avec et sans panne.

Usage : python src/regler_suivi.py   (environ une minute, avec les annonces de data/raw)
Résultat : docs/resultats/12_suivi.json
"""
import gzip
import json
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta

from joblib import Parallel, delayed

from annotation import lire_lot
from faisabilite import RESULTATS
from journee import passe_l_entree
from mesurer_besoin import mois_entre
from suivi_semaine import NOMS, PARTS, SUIVI, comparer, compter, semaines_vides
from telecharger_echantillon import BRUT
from tfidf import COEURS
from trieur import Trieur

# Ce qui pourrait changer un jour dans les annonces. Chaque panne modifie les annonces de contrôle avant le tri.
PANNES = {
    "aucune": lambda a: a,
    "descriptions vides": lambda a: a | {"description": ""},
    "mots-clés officiels renommés": lambda a: a | {"mots_cles": []},
    "codes CPV illisibles": lambda a: a | {"cpv": None},
}


def lire(genre: str, mois: date) -> list[dict]:
    with gzip.open(BRUT / f"{genre}_{mois:%Y-%m}.jsonl.gz", "rt", encoding="utf-8") as f:
        return [json.loads(ligne) for ligne in f]


def compter_le_mois(mois: date, pannes: list[str], appris: set[str]) -> dict[tuple[str, date], Counter]:
    """Les comptes de chaque semaine, panne par panne. Une semaine à cheval sur deux mois sera additionnée ensuite."""
    textes = {a["idweb"]: a for a in lire("textes", mois)}
    semaines = defaultdict(list)
    for a in lire("fiches", mois):
        if a["nature_libelle"] == "Avis de marché":
            jour = date.fromisoformat(a["dateparution"][:10])
            texte = textes.get(a["idweb"], {})
            semaines[jour - timedelta(days=jour.weekday())].append({
                "idweb": a["idweb"], "objet": a["objet"], "description": texte.get("description") or "",
                "mots_cles": a["descripteur_libelle"], "cpv": texte.get("cpv_principal")})
    trieur, resultat = Trieur(), {}
    for lundi, annonces in semaines.items():
        for panne in pannes:
            avis = [b | {"gardee": passe_l_entree(b["mots_cles"], b["cpv"])} for b in map(PANNES[panne], annonces)]
            compte = compter(avis, trieur)
            if appris:  # le modèle est trop sûr de lui sur les annonces de son entraînement : sa confiance est mesurée sans elles
                nouvelles = compter([a for a in avis if a["idweb"] not in appris], trieur)
                # Pas de « |= » ici : entre deux Counter, il garde le plus grand nombre au lieu de remplacer.
                compte = Counter({**compte, "notees": nouvelles["notees"], "confiance_basse": nouvelles["confiance_basse"]})
            resultat[panne, lundi] = compte
    return resultat


def additionner(periode: list[date], pannes: list[str], appris: set[str]) -> dict[tuple[str, date], Counter]:
    debut, fin = periode
    mois = [m for m, _ in mois_entre(debut.replace(day=1), fin)]
    total = defaultdict(Counter)
    for partie in Parallel(n_jobs=COEURS)(delayed(compter_le_mois)(m, pannes, appris) for m in mois):
        for cle, compte in partie.items():
            total[cle] += compte
    return {(panne, lundi): c for (panne, lundi), c in sorted(total.items()) if debut <= lundi and lundi + timedelta(days=7) <= fin}


def rejouer(semaines: list[Counter], reference: dict[str, float]) -> dict:
    """Le suivi comme s'il avait tourné chaque lundi."""
    taille, alertes = SUIVI["semaines"], Counter()
    fenetres = [semaines[i:i + taille] for i in range(len(semaines) - taille + 1)]
    en_alerte = 0
    for f in fenetres:
        touchees = [l["nom"] for l in comparer(f, reference) if l["alerte"]] + (["avis"] if semaines_vides(f) else [])
        alertes.update(touchees)
        en_alerte += bool(touchees)
    return {"lundis": len(fenetres), "avec_alerte": en_alerte, "parts_en_alerte": {NOMS.get(n, "Nombre d'avis"): k for n, k in alertes.most_common()}}


def main() -> None:
    appris = {a["idweb"] for a in lire_lot("entrainement")}
    passe = additionner(SUIVI["reference"], ["aucune"], appris)
    total = sum(passe.values(), Counter())
    reference = {nom: round(total[haut] / total[bas], 4) for nom, (haut, bas) in PARTS.items()}
    controle = additionner(SUIVI["controle"], list(PANNES), set())
    resultat = {"reference": reference, "semaines_de_reference": len(passe), "avis": total["avis"], "passent_l_entree": total["gardees"],
                "rejoue_sur_la_reference": rejouer(list(passe.values()), reference),
                "rejoue_sur_le_controle": {p: rejouer([c for (q, _), c in controle.items() if q == p], reference) for p in PANNES}}
    texte = json.dumps(resultat, ensure_ascii=False, indent=2)
    (RESULTATS / "12_suivi.json").write_text(texte + "\n", encoding="utf-8")
    print(texte)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
