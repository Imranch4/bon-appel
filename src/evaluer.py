"""Note toutes les méthodes sur les 300 annonces de test. Une seule fois.

Usage : python src/evaluer.py verifier     (modèles et étiquettes inchangés ? n'affiche aucune annonce)
        python src/evaluer.py repetition   (le même calcul sur le petit lot, pour essayer le programme)
        python src/evaluer.py test <chemin de resultats_evaluation.zip>
Résultats : docs/resultats/09_evaluation.json et 09_reponses.csv. S'ils existent, le programme refuse de recommencer.
"""
import csv
import hashlib
import json
import sys
import zipfile
from datetime import date
from pathlib import Path

import numpy as np

from annotation import ANNOTATION, CATEGORIES, lire_lot, lire_reponses
from faisabilite import RACINE, RESULTATS, charger, lignes
from mesurer_besoin import mois_entre
from mots_cles import classer, lire_regle, preparer
from notes import CODES, HORS_SUJET, ecart, en_nombres, f1_moyen, fourchette, noter, part
from ranger_petit_modele import DOSSIER, MODELES, chronometrer, coeurs_rapide_et_lent, comparer
from regles import REGLES
from tirer_lot import empreinte

METHODES = {
    "regle_premiere": "Règle par mots-clés, première version",
    "regle_corrigee": "Règle par mots-clés, corrigée",
    "tfidf": "TF-IDF",
    "petit_modele": "Petit modèle spécialisé",
    "grand_modele": "Grand modèle",
}
REGLES_PAR_MOTS = {"regle_premiere": RACINE / "config" / "mots_cles_premiere.toml",
                   "regle_corrigee": RACINE / "config" / "mots_cles.toml"}
BILAN, REPONSES = RESULTATS / "09_evaluation.json", RESULTATS / "09_reponses.csv"
PRIX, DATA_IA = REGLES["prix"], CODES.index("data_ia")


def empreintes_des_methodes() -> dict[str, str]:
    """Un code par méthode. Il change si la méthode change. Pour une règle, les commentaires ne comptent pas."""
    codes = {nom: hashlib.sha256(json.dumps(lire_regle(f), ensure_ascii=False).encode()).hexdigest()
             for nom, f in REGLES_PAR_MOTS.items()}
    for nom, fichier in (("tfidf", MODELES / "tfidf.joblib"), ("petit_modele", DOSSIER / "modele.onnx")):
        if not fichier.exists():
            raise SystemExit(f"Il manque un modèle : {fichier}")
        with open(fichier, "rb") as f:
            codes[nom] = hashlib.file_digest(f, "sha256").hexdigest()
    return codes


def verifier() -> None:
    """S'arrête si une méthode, une annonce ou une étiquette a changé depuis qu'elle a été fixée."""
    if changees := [n for n, code in empreintes_des_methodes().items() if code != REGLES["evaluation"]["empreintes"][n]]:
        raise SystemExit(f"Ces méthodes ont changé depuis qu'elles ont été fixées : {changees}")
    publie = lambda nom: json.loads((RESULTATS / nom).read_text(encoding="utf-8"))
    ids, jury = [a["idweb"] for a in lire_lot("test")], lire_reponses("test", "jury")
    if empreinte(ids) != publie("05_tirage.json")["test"]["empreinte"]:
        raise SystemExit("Les annonces de test ne sont plus celles qui ont été tirées")
    if empreinte([f"{i}:{jury[i]['categorie']}" for i in ids]) != publie("05_jury.json")["empreinte_des_reponses"]:
        raise SystemExit("Les étiquettes du jury ont changé")


def lire_origines(lot: str) -> dict[str, dict]:
    with open(ANNOTATION / f"{lot}_origine.csv", encoding="utf-8", newline="") as f:
        return {l["idweb"]: l for l in csv.DictReader(f)}


def avec_mot_cle_officiel(lot: str, ids: list[str]) -> np.ndarray:
    """Vrai si l'acheteur a mis un mot-clé informatique : c'est le filtre gratuit du site du BOAMP."""
    mois = [d for d, _ in mois_entre(*REGLES["periodes"][lot])]
    officiels = {l["idweb"]: l["mot_cle"] for l in lignes(charger(mois, mois), "select idweb, mot_cle from complet")}
    return np.array([officiels[i] for i in ids])


def cout_pour_1000(secondes: float, carte: bool = False) -> float:
    """Prix en dollars de 1 000 annonces, sur une machine louée à la seconde et occupée sans pause."""
    par_seconde = PRIX["processeur"] * PRIX["processeurs_loues"] + PRIX["go_de_memoire"] * PRIX["go_loues"]
    return 1000 * secondes * (par_seconde + PRIX["carte_graphique"] * carte)


def arrondir(x: float, chiffres: int = 3) -> float:
    """Garde les chiffres utiles : 0,000123 reste lisible."""
    return float(f"{x:.{chiffres}g}")


def mesurer(annonces: list[dict]) -> tuple[dict[str, np.ndarray], dict[str, dict]]:
    """Réponses et temps des méthodes qui tournent sur le PC, avec un seul cœur."""
    import joblib
    from petit_modele import PetitModele

    regles = {nom: preparer(lire_regle(f)) for nom, f in REGLES_PAR_MOTS.items()}
    methodes = {nom: (lambda lot, r=r: en_nombres([classer(a, r)[0] for a in lot])) for nom, r in regles.items()}
    methodes["tfidf"] = joblib.load(MODELES / "tfidf.joblib").predict
    methodes["petit_modele"] = PetitModele(DOSSIER, coeurs=1).probabilites
    rapide, lent = coeurs_rapide_et_lent()
    une_sur_cinq = sorted(annonces, key=lambda a: len(a["objet"]) + len(a["description"]))[2::5]
    reponses, temps = {}, {}
    for nom, repondre in methodes.items():
        sorties, vite = chronometrer(repondre, annonces, rapide)
        _, lentement = chronometrer(repondre, une_sur_cinq, lent)
        reponses[nom] = sorties if sorties.ndim == 1 else sorties.argmax(1)
        temps[nom] = {"coeur_rapide": vite, "coeur_lent": lentement, "dollars_pour_1000": {
            "coeur_rapide": arrondir(cout_pour_1000(vite["moyenne"])), "coeur_lent": arrondir(cout_pour_1000(lentement["moyenne"]))}}
    return reponses, temps


def temps_du_grand(lignes_recues: list[dict]) -> dict:
    """Temps et prix du grand modèle. La première annonce attend le chargement du modèle : elle ne compte pas."""
    secondes = [float(l["secondes"]) for l in lignes_recues][1:]
    lus = float(np.mean([int(l["morceaux_lus"]) for l in lignes_recues]))
    return {"carte_graphique": {"annonces": len(secondes), "moyenne": round(float(np.mean(secondes)), 4),
                                "mediane": round(float(np.median(secondes)), 4),
                                "95_sur_100_sous": round(float(np.quantile(secondes, 0.95)), 4)},
            "morceaux_lus": round(lus), "dollars_pour_1000": {
                "carte_graphique": arrondir(cout_pour_1000(float(np.mean(secondes)), carte=True)),
                "api": arrondir(1000 * lus * PRIX["api_million_de_morceaux_lus"] / 1e6)}}


def methode_designee(verdict: str) -> str:
    """La règle écrite dans le cahier des charges : à égalité, ou sans conclusion, la méthode simple gagne."""
    return "petit_modele" if verdict == "A est meilleure" else "tfidf"


def evaluer(vrai: np.ndarray, reponses: dict[str, np.ndarray], origines: np.ndarray, poids: np.ndarray,
            officiel: np.ndarray) -> dict:
    """Toutes les notes. Ne lit aucun fichier : le même calcul sert à la répétition et au test."""
    informatique, entree, data_ia = vrai != HORS_SUJET, origines != "hors_entree", vrai == DATA_IA
    liste = lambda s: {"precision": round(part(informatique, s, poids), 3), "trouvees": round(part(s, informatique, poids), 3)}
    objectifs, methodes = REGLES["objectifs"], {}
    for nom, r in reponses.items():
        note = noter(vrai, [r], origines, poids)
        note["fourchette_rappel_data_ia"] = [round(x, 3) for x in fourchette(
            lambda i: part((r == DATA_IA)[i], data_ia[i]), len(vrai))]
        note["liste_du_matin"] = liste(entree & (r != HORS_SUJET))
        del note["matinee"]
        note["objectifs_atteints"] = {c: note[c] >= objectifs[c] for c in ("f1_moyen", "rappel_data_ia", "precision_de_la_liste")}
        note["erreurs"] = int((r != vrai).sum())
        # Une ligne par vraie catégorie, une colonne par réponse donnée.
        note["confusions"] = np.bincount(vrai * len(CODES) + r, minlength=len(CODES) ** 2).reshape(len(CODES), -1).tolist()
        methodes[nom] = note
    ecarts = [{"a": a, "b": b, **comparer(vrai, reponses[a], reponses[b])} for a, b in REGLES["evaluation"]["comparaisons"]]
    decisif = next(e for e in ecarts if (e["a"], e["b"]) == ("petit_modele", "tfidf"))
    effectifs = dict(zip(CODES, np.bincount(vrai, minlength=len(CODES)).tolist()))
    return {"annonces": len(vrai), "par_categorie": effectifs,
            "trop_rares_pour_juger": [c for c, n in effectifs.items() if n < REGLES["jugement"]["cas_minimum_par_categorie"]],
            "methodes": methodes, "filtre_officiel": liste(officiel), "entree_sans_tri": liste(entree), "ecarts": ecarts,
            "methode_designee_par_la_regle": methode_designee(decisif["verdict"])}


def ecrire_reponses(ids: list[str], vrai: np.ndarray, reponses: dict[str, np.ndarray], fichier: Path) -> None:
    """Numéro d'annonce, étiquette et réponse de chaque méthode. Aucun texte : l'annonce se retrouve sur le BOAMP."""
    with open(fichier, "w", encoding="utf-8", newline="") as f:
        ecrivain = csv.writer(f, lineterminator="\n")
        ecrivain.writerow(["idweb", "etiquette", *reponses])
        ecrivain.writerows([i, CODES[v], *(CODES[r[k]] for r in reponses.values())] for k, (i, v) in enumerate(zip(ids, vrai)))


def afficher(r: dict) -> None:
    print(f"Grand modèle, petit lot relu : {r['grand_modele_petit_lot_relu']}")
    print(f"\n{r['annonces']} annonces : {r['par_categorie']}. Trop rares pour juger : {r['trop_rares_pour_juger'] or 'aucune'}")
    for nom, m in r["methodes"].items():
        t = m["temps"]
        vitesse = " / ".join(f"{t[c]['mediane']:.4f} s" for c in ("coeur_rapide", "coeur_lent", "carte_graphique") if c in t)
        print(f"\n{METHODES[nom]} : F1 {m['f1_moyen']:.3f} {m['fourchette_f1']}, {m['erreurs']} erreurs\n"
              f"  par catégorie {m['f1_par_categorie']}\n  « Data et IA » trouvées {m['rappel_data_ia']:.0%} {m['fourchette_rappel_data_ia']}, "
              f"précision {m['precision_de_la_liste']:.0%}, liste du matin {m['liste_du_matin']}\n"
              f"  {vitesse}, dollars pour 1 000 : {t['dollars_pour_1000']}")
    print(f"\nFiltre officiel : {r['filtre_officiel']}. Entrée sans tri : {r['entree_sans_tri']}")
    for e in r["ecarts"]:
        print(f"{e['a']} (A) moins {e['b']} (B) : {e['ecart']:+.3f} {e['fourchette']} : {e['verdict']}")
    print("Méthode désignée par la règle :", METHODES[r["methode_designee_par_la_regle"]])


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action not in ("verifier", "repetition", "test") or (action == "test") != (len(sys.argv) == 3):
        sys.exit("Indique une action : verifier, repetition, ou test <chemin de resultats_evaluation.zip>")
    if action != "repetition":
        if deja := [f.name for f in (BILAN, REPONSES) if f.exists()]:
            sys.exit(f"Le test a déjà servi : {deja}. Il ne sert qu'une fois.")
        verifier()
        if action == "verifier":
            print("Rien n'a changé : méthodes, annonces de test et étiquettes sont celles qui ont été fixées.")
            return
    from ranger_etiquettes import COPIE, lire

    lot, qui = ("test", "jury") if action == "test" else ("petit_lot", REGLES["accord"]["petit_lot_etiquete_par"])
    annonces, etiquettes, origines = lire_lot(lot), lire_reponses(lot, qui), lire_origines(lot)
    ids = [a["idweb"] for a in annonces]
    with zipfile.ZipFile(sys.argv[2] if action == "test" else COPIE) as z:
        grand, machine = lire(z, lot, set(ids)), z.read("machine.txt").decode("utf-8").splitlines()[:2]
        # Le grand modèle a relu le petit lot juste avant : répond-il comme à l'étape de l'étiquetage ?
        avant = lire_reponses("petit_lot", "grand_modele")
        relu = lire(z, "petit_lot", set(avant))
    memes = sum(avant[i]["categorie"] == r["categorie"] for i, r in relu.items())
    vrai = en_nombres([etiquettes[i]["categorie"] for i in ids])
    officiel = avec_mot_cle_officiel(lot, ids)
    reponses, temps = mesurer(annonces)
    reponses["grand_modele"] = en_nombres([grand[i]["categorie"] for i in ids])
    temps["grand_modele"] = temps_du_grand(list(grand.values()))

    resultat = evaluer(vrai, reponses, np.array([origines[i]["origine"] for i in ids]),
                       np.array([float(origines[i]["poids"]) for i in ids]), officiel)
    for nom in METHODES:
        resultat["methodes"][nom]["temps"] = temps[nom]
    resultat = {"evalue_le": date.today().isoformat(), "lot": lot, "grand_modele_sur": machine,
                "grand_modele_petit_lot_relu": {"annonces": len(relu), "meme_reponse_qu_avant": memes}, **resultat}
    if action == "test":
        ecrire_reponses(ids, vrai, reponses, REPONSES)
        BILAN.write_text(json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    afficher(resultat)


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
