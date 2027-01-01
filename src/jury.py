"""Étiquette le test avec un jury de trois IA, puis vérifie leurs réponses.

Usage : python src/jury.py preparer     (un dossier par juré : le guide et les annonces, dans un ordre différent)
        python src/jury.py depouiller   (majorité, accord entre jurés, comparaison avec les codes des acheteurs)
Les jurés travaillent entre les deux commandes. Chacun ne lit que son dossier : ni les méthodes du
projet, ni les réponses des autres. Résultat : docs/resultats/05_jury.json
"""
import csv
import json
import random
import shutil
import sys
from collections import Counter
from itertools import combinations

from accord import desaccords, fourchette, kappa
from annotation import ANNOTATION, CATEGORIES, COLONNES, GUIDE, fichier_reponses, lire_lot, raison_du_verrou
from faisabilite import RESULTATS, charger, lignes
from mesurer_besoin import mois_entre
from regles import REGLES
from tirer_lot import empreinte

JURY = ANNOTATION / "jury"
JURES = REGLES["jury"]["jures"]
PAR_FICHIER = 50

# Ce que veut dire le code CPV choisi par l'acheteur, quand il est assez précis. Le début le plus long
# gagne. None : trop vague pour choisir, comme 72000000 « services informatiques ».
CODES_ACHETEURS = {
    "48": "logiciel", "4873": "cybersecurite", "488": None, "4882": "infrastructure",
    "72": None, "72150": "conseil", "7221": "logiciel", "7222": "conseil", "7223": "logiciel", "72246": "conseil",
    "72253": "conseil", "7226": "logiciel", "72310": "data_ia", "72314": "data_ia", "72316": "data_ia",
    "72315": "infrastructure", "72317": "infrastructure", "72318": "infrastructure", "72319": "hors_sujet",
    "72413": "logiciel", "72416": "logiciel", "7242": "logiciel", "72514": "infrastructure", "726": "conseil",
    "727": "infrastructure", "728": "conseil", "302": "hors_sujet", "503": "hors_sujet",
    "324": "infrastructure", "642": "infrastructure",
}
VAGUES = ("30", "32", "50", "51", "64")  # familles qui mélangent informatique et autres achats


def sens_du_code(cpv: str | None) -> str | None:
    """Catégorie annoncée par le code de l'acheteur, ou None s'il est absent ou trop vague."""
    if not cpv:
        return None
    for longueur in range(len(cpv), 1, -1):
        if cpv[:longueur] in CODES_ACHETEURS:
            return CODES_ACHETEURS[cpv[:longueur]]
    return None if cpv.startswith(VAGUES) else "hors_sujet"


def majorite(reponses: list[str]) -> tuple[str, str]:
    """(catégorie, façon de décider). Si les trois jurés sont en désaccord, le premier de la liste décide."""
    categorie, voix = Counter(reponses).most_common(1)[0]
    if voix == 1:
        return reponses[0], "aucune majorité"
    return categorie, "unanimité" if voix == len(reponses) else "majorité"


def preparer() -> None:
    if verrou := raison_du_verrou():
        sys.exit(verrou)
    annonces = list(enumerate(lire_lot("test"), 1))
    for graine, jure in enumerate(JURES):
        dossier = JURY / jure
        dossier.mkdir(parents=True)  # refuse d'écraser le travail d'un juré
        shutil.copy(GUIDE, dossier / "guide.md")
        ordre = random.Random(graine).sample(annonces, len(annonces))
        for k in range(0, len(ordre), PAR_FICHIER):
            texte = "\n\n".join(f"=== ANNONCE {n} ===\nTITRE : {a['objet']}\nDESCRIPTION : {a['description']}"
                                for n, a in ordre[k:k + PAR_FICHIER])
            (dossier / f"annonces_{k // PAR_FICHIER + 1}.txt").write_text(texte + "\n", encoding="utf-8")
    print(f"{len(annonces)} annonces préparées pour {len(JURES)} jurés")


def lire_jure(jure: str, total: int) -> list[dict]:
    """Réponses d'un juré, dans l'ordre des numéros. Refuse un oubli, un doublon ou une catégorie inconnue."""
    reponses = []
    for fichier in sorted((JURY / jure).glob("reponses_*.csv")):
        with open(fichier, encoding="utf-8-sig", newline="") as f:
            reponses += csv.DictReader(f)
    if sorted(int(r["numero"]) for r in reponses) != list(range(1, total + 1)):
        raise ValueError(f"{jure} : il manque des annonces, ou certaines sont en double")
    if inconnues := {r["categorie"] for r in reponses} - set(CATEGORIES):
        raise ValueError(f"{jure} : catégories inconnues {inconnues}")
    return sorted(reponses, key=lambda r: int(r["numero"]))


def comparer_aux_acheteurs(categories: list[str], cpv: list[str | None]) -> dict:
    """Compare les réponses aux codes choisis par des personnes : les acheteurs publics."""
    precis = [(c, s) for c, code in zip(categories, cpv) if (s := sens_du_code(code))]
    # Question plus simple : informatique ou non ? Les codes 72 et 48 disent oui, même quand ils sont vagues.
    binaire = [(c != "hors_sujet", code[:2] in ("72", "48")) for c, code in zip(categories, cpv)
               if code and not code.startswith(VAGUES)]
    return {
        "codes_assez_precis": len(precis), "meme_categorie": sum(c == s for c, s in precis),
        "kappa_categorie": round(kappa(*map(list, zip(*precis))), 3),
        "codes_pour_informatique_ou_non": len(binaire), "meme_reponse_informatique": sum(c == s for c, s in binaire),
        "kappa_informatique": round(kappa(*map(list, zip(*binaire))), 3),
    }


def depouiller() -> None:
    annonces = lire_lot("test")
    jures = {j: lire_jure(j, len(annonces)) for j in JURES}
    reponses = {j: [r["categorie"] for r in l] for j, l in jures.items()}
    decisions = [majorite(list(r)) for r in zip(*reponses.values())]
    finales = [c for c, _ in decisions]
    with open(fichier_reponses("test", "jury"), "w", encoding="utf-8", newline="") as f:
        ecrivain = csv.writer(f, lineterminator="\n")
        ecrivain.writerow(COLONNES)
        ecrivain.writerows([a["idweb"], c, "" if facon == "unanimité" else "oui", facon]
                           for a, (c, facon) in zip(annonces, decisions))

    mois = [d for d, _ in mois_entre(*REGLES["periodes"]["test"])]
    codes = {l["idweb"]: l["cpv_principal"] for l in lignes(charger(mois, mois), "select idweb, cpv_principal from complet")}
    with open(ANNOTATION / "test_origine.csv", encoding="utf-8", newline="") as f:
        origines = {l["idweb"]: l["origine"] for l in csv.DictReader(f)}
    paires = {f"{a} et {b}": [round(x, 3) for x in (kappa(reponses[a], reponses[b]), *fourchette(reponses[a], reponses[b]))]
              for a, b in combinations(JURES, 2)}
    resultat = {
        "annonces": len(annonces), "jures": JURES, "decisions": dict(Counter(f for _, f in decisions)),
        "kappa_par_paire": paires, "kappa_moyen": round(sum(k[0] for k in paires.values()) / len(paires), 3),
        "doutes": {j: sum(r["doute"].strip().lower() == "oui" for r in l) for j, l in jures.items()},
        "accord_de_chaque_jure_avec_la_decision": {
            j: sum(a == b for a, b in zip(r, finales)) for j, r in reponses.items()},
        "par_categorie_et_origine": {c: {o: sum(x == c and origines[a["idweb"]] == o for a, x in zip(annonces, finales))
                                         for o in REGLES["tirage"]["test"]} for c in CATEGORIES},
        "confusions": {f"{a} et {b}": sum(n for x in combinations(JURES, 2)
                                          for p, n in desaccords(reponses[x[0]], reponses[x[1]]) if p == (a, b))
                       for a, b in combinations(sorted(CATEGORIES), 2)},
        # Un code qui change si une seule réponse change : le test ne doit plus bouger.
        "empreinte_des_reponses": empreinte([f"{a['idweb']}:{c}" for a, c in zip(annonces, finales)]),
        "acheteurs": comparer_aux_acheteurs(finales, [codes[a["idweb"]] for a in annonces]),
    }
    (RESULTATS / "05_jury.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resultat, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    actions = {"preparer": preparer, "depouiller": depouiller}
    if len(sys.argv) < 2 or sys.argv[1] not in actions:
        sys.exit(f"Indique une action : {' ou '.join(actions)}")
    actions[sys.argv[1]]()
