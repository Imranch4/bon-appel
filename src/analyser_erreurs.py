"""Après le test : comprendre les erreurs. Aucune note du test n'est changée ici.

Usage : python src/analyser_erreurs.py verifications   (deux calculs en plus : docs/resultats/09_verifications.json)
        .venv\\Scripts\\streamlit run app\\erreurs.py --server.address localhost  (la page pour lire 30 erreurs, seulement sur le PC)
        python src/analyser_erreurs.py bilan           (après la lecture : docs/resultats/09_erreurs.json)
"""
import csv
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from annotation import ANNOTATION, lire_lot, lire_reponses
from evaluer import METHODES, REPONSES, avec_mot_cle_officiel, lire_origines
from faisabilite import RESULTATS
from notes import CODES, HORS_SUJET, en_nombres, f1_moyen, fourchette, part
from ranger_petit_modele import comparer
from regles import REGLES

VERIFICATIONS, BILAN_ERREURS = RESULTATS / "09_verifications.json", RESULTATS / "09_erreurs.json"
MOTS_ESSAYES = 40  # par annonce : les premiers mots différents de 4 lettres ou plus
MODELES_COMPARES = ("tfidf", "petit_modele", "grand_modele")
CAUSES = {
    "mot_trompeur": "Un mot trompe la méthode",
    "deux_sujets": "L'annonce mélange plusieurs sujets",
    "texte_pauvre": "Le texte est trop court ou trop vague",
    "etiquette_douteuse": "La réponse attendue me semble fausse",
    "autre": "Autre, ou je ne sais pas",
}


def lire_resultats(fichier: Path = REPONSES) -> list[dict]:
    """Une ligne par annonce de test : numéro, étiquette et réponse de chaque méthode."""
    with open(fichier, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def tirer_erreurs(resultats: list[dict]) -> list[dict]:
    """Annonces tirées au sort parmi celles où au moins un des trois modèles se trompe. Toujours les mêmes."""
    fausses = [r for r in resultats if any(r[m] != r["etiquette"] for m in MODELES_COMPARES)]
    reglage = REGLES["erreurs"]
    return random.Random(reglage["graine"]).sample(fausses, min(reglage["nombre"], len(fausses)))


def consequence(etiquette: str, reponse: str) -> str:
    """Ce que la réponse change pour le commercial qui lit la liste."""
    if reponse == etiquette:
        return "Bonne réponse"
    if reponse == "hors_sujet":
        return "Marché manqué"
    return "Annonce inutile" if etiquette == "hors_sujet" else "Mauvaise catégorie"


def compter_consequences(resultats: list[dict]) -> dict[str, dict[str, int]]:
    return {m: dict(Counter(consequence(r["etiquette"], r[m]) for r in resultats)) for m in METHODES}


def fichier_causes(dossier: Path = ANNOTATION) -> Path:
    return dossier / "erreurs_causes.csv"


def lire_causes(dossier: Path = ANNOTATION) -> dict[str, dict]:
    if not (fichier := fichier_causes(dossier)).exists():
        return {}
    with open(fichier, encoding="utf-8", newline="") as f:
        return {l["idweb"]: l for l in csv.DictReader(f)}


def enregistrer_cause(idweb: str, cause: str, note: str = "", dossier: Path = ANNOTATION) -> None:
    """Ajoute ou remplace une cause. Le fichier est écrit à part, puis échangé : une coupure ne l'abîme pas."""
    if cause not in CAUSES:
        raise ValueError(f"cause inconnue : {cause}")
    causes = lire_causes(dossier) | {idweb: {"idweb": idweb, "cause": cause, "note": " ".join(note.split())}}
    provisoire = fichier_causes(dossier).with_suffix(".tmp")
    with open(provisoire, "w", encoding="utf-8", newline="") as f:
        ecrivain = csv.DictWriter(f, ["idweb", "cause", "note"], lineterminator="\n")
        ecrivain.writeheader()
        ecrivain.writerows(causes.values())
    provisoire.replace(fichier_causes(dossier))


def comparer_au_filtre(vrai: np.ndarray, gardees: np.ndarray, officiel: np.ndarray, poids: np.ndarray) -> dict:
    """La liste d'une méthode face au filtre officiel : marchés manqués, annonces inutiles, écarts pondérés."""
    informatique = vrai != HORS_SUJET
    calculs = {
        "trouvees": lambda i: part(gardees[i], informatique[i], poids[i]) - part(officiel[i], informatique[i], poids[i]),
        "precision": lambda i: part(informatique[i], gardees[i], poids[i]) - part(informatique[i], officiel[i], poids[i])}
    return {"marches_manques": int((informatique & ~gardees).sum()), "annonces_inutiles": int((~informatique & gardees).sum()),
            "ecarts_avec_le_filtre": {nom: {"ecart": round(f(np.arange(len(vrai))), 3),
                                            "fourchette": [round(x, 3) for x in fourchette(f, len(vrai))]}
                                      for nom, f in calculs.items()}}


def verifications() -> dict:
    """Deux questions posées après avoir vu les notes : elles vérifient la conclusion, elles ne la remplacent pas."""
    resultats, jury, origines = lire_resultats(), lire_reponses("test", "jury"), lire_origines("test")
    ids = [r["idweb"] for r in resultats]
    vrai = en_nombres([r["etiquette"] for r in resultats])
    reponses = {m: en_nombres([r[m] for r in resultats]) for m in METHODES}
    unanime = np.array([jury[i]["note"] == "unanimité" for i in ids])
    entree = np.array([origines[i]["origine"] != "hors_entree" for i in ids])
    poids, officiel = np.array([float(origines[i]["poids"]) for i in ids]), avec_mot_cle_officiel("test", ids)
    informatique = vrai != HORS_SUJET
    return {
        "jury_unanime": {
            "annonces": int(unanime.sum()),
            "f1_moyen": {m: round(f1_moyen(vrai[unanime], [r[unanime]]), 3) for m, r in reponses.items()},
            "ecarts": [{"a": a, "b": b, **comparer(vrai[unanime], reponses[a][unanime], reponses[b][unanime])}
                       for a, b in REGLES["evaluation"]["comparaisons"]]},
        "liste_du_matin": {
            "marches_informatiques": int(informatique.sum()),
            "filtre_officiel": {"marches_manques": int((informatique & ~officiel).sum()),
                                "annonces_inutiles": int((~informatique & officiel).sum())},
            **{m: comparer_au_filtre(vrai, entree & (r != HORS_SUJET), officiel, poids) for m, r in reponses.items()}},
        "erreurs": {"au_moins_un_modele_faux": sum(any(r[m] != r["etiquette"] for m in MODELES_COMPARES) for r in resultats),
                    "les_trois_faux": sum(all(r[m] != r["etiquette"] for m in MODELES_COMPARES) for r in resultats),
                    "consequences": compter_consequences(resultats)},
    }


def sans_le_mot(annonce: dict, mot: str) -> dict:
    return {c: re.sub(rf"\b{re.escape(mot)}\b", " ", annonce[c], flags=re.IGNORECASE) for c in ("objet", "description")}


def mots_decisifs(annonce: dict, attendue: str, repondre) -> list[str]:
    """Mots qui trompent la méthode à eux seuls : sans ce mot, la réponse devient la bonne."""
    texte = f"{annonce['objet']} {annonce['description']}".lower()
    mots = list(dict.fromkeys(re.findall(r"[^\W\d_]{4,}", texte)))[:MOTS_ESSAYES]
    reponses = repondre([sans_le_mot(annonce, m) for m in mots]) if mots else []
    return [m for m, r in zip(mots, reponses) if CODES[r] == attendue]


def bilan_des_erreurs() -> dict:
    """Causes notées, et nombre d'erreurs qu'un seul mot suffit à expliquer.

    Ce nombre n'est pas donné cause par cause : des causes ont été notées en regardant ces mots.
    """
    import joblib
    from petit_modele import PetitModele
    from ranger_petit_modele import DOSSIER, MODELES

    erreurs, causes, annonces = tirer_erreurs(lire_resultats()), lire_causes(), {a["idweb"]: a for a in lire_lot("test")}
    if manquantes := [e["idweb"] for e in erreurs if e["idweb"] not in causes]:
        sys.exit(f"Il reste {len(manquantes)} erreurs à lire : streamlit run app/erreurs.py")
    petit = PetitModele(DOSSIER, coeurs=4)
    # Le grand modèle n'est pas essayé : il faudrait lui envoyer plus de mille textes.
    methodes = {"tfidf": joblib.load(MODELES / "tfidf.joblib").predict, "petit_modele": lambda lot: petit.probabilites(lot).argmax(1)}
    details = []
    for e in erreurs:
        for nom, repondre in methodes.items():
            if e[nom] != e["etiquette"]:
                details.append({"idweb": e["idweb"], "methode": nom, "cause": causes[e["idweb"]]["cause"], "reponse": e[nom],
                                "attendue": e["etiquette"], "mots": mots_decisifs(annonces[e["idweb"]], e["etiquette"], repondre)})
    return {"annonces": len(erreurs), "causes": {c: sum(x["cause"] == c for x in causes.values()) for c in CAUSES},
            "erreurs_de_tfidf_et_du_petit_modele": len(details), "corrigees_sans_un_mot": sum(bool(d["mots"]) for d in details),
            "details": details}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    actions = {"verifications": (verifications, VERIFICATIONS), "bilan": (bilan_des_erreurs, BILAN_ERREURS)}
    if len(sys.argv) != 2 or sys.argv[1] not in actions:
        sys.exit("Indique une action : verifications ou bilan")
    calculer, fichier = actions[sys.argv[1]]
    resultat = json.dumps(calculer(), ensure_ascii=False, indent=2)
    fichier.write_text(resultat + "\n", encoding="utf-8")
    print(resultat)
