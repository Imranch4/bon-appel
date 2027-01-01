"""Vérifie, range et note le petit modèle rapporté de Google Colab.

1. Les essais sont contrôlés et le choix du modèle est refait sur le PC.
2. Le petit modèle est comparé à TF-IDF, sur les mêmes annonces cachées.
3. Il répond au petit lot avec un seul cœur du processeur : mêmes réponses que sur Colab ? à quelle vitesse ?

Usage : python src/ranger_petit_modele.py <chemin de resultats_fine_tuning.zip>   (environ 2 minutes)
Résultats : modeles/petit_modele/, mlflow.db et docs/resultats/08_petit_modele.json
"""
import ctypes
import hashlib
import io
import json
import os
import shutil
import sqlite3
import sys
import time
import zipfile
from contextlib import closing
from pathlib import Path

import joblib
import numpy as np

from annotation import lire_reponses
from entrainer import choisir
from entrainer_tfidf import BASE, MODELES, entrainement
from faisabilite import RESULTATS
from notes import CODES, afficher, ecart, en_nombres, f1_moyen, f1_par_categorie, noter, petit_lot
from petit_modele import PetitModele
from regles import REGLES, juger

PETIT = REGLES["petit_modele"]
DOSSIER = MODELES / "petit_modele"


def lire_essais(archive: zipfile.ZipFile, ids: list[str]) -> dict[tuple[str, float], dict]:
    """Les six essais. Refuse un essai absent, d'autres annonces ou des probabilités impossibles."""
    essais = {}
    for candidat in PETIT["candidats"]:
        for vitesse in PETIT["vitesses"]:
            nom = f"{candidat['nom']}_{vitesse}"
            essai = dict(np.load(io.BytesIO(archive.read(f"essais/{nom}.npz"))))
            if essai["idweb"].tolist() != ids:
                raise ValueError(f"{nom} : les annonces ne sont pas celles qui étaient attendues")
            p = essai["probabilites"]
            if p.shape != (len(ids), len(CODES)) or not np.allclose(p.sum(1), 1, atol=1e-3):
                raise ValueError(f"{nom} : probabilités incorrectes")
            essais[candidat["nom"], vitesse] = essai
    return essais


def ranger(archive: zipfile.ZipFile) -> str:
    """Copie le modèle et le carnet MLflow. Rend l'empreinte du modèle, qui permet de reconnaître sa version."""
    DOSSIER.mkdir(parents=True, exist_ok=True)
    for fichier in ("modele.onnx", "tokenizer.json", "reglages.json"):
        with archive.open(f"modele/{fichier}") as source, open(DOSSIER / fichier, "wb") as cible:
            shutil.copyfileobj(source, cible)
    recue = MODELES / "mlflow_recue.db"
    recue.write_bytes(archive.read("mlflow.db"))
    if BASE.exists() and (perdus := noms_des_essais(BASE) - noms_des_essais(recue)):
        raise SystemExit(f"Le carnet reçu ne contient pas ces essais du PC, il n'est pas remplacé : {sorted(perdus)}")
    recue.replace(BASE)
    with open(DOSSIER / "modele.onnx", "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def noms_des_essais(base: Path) -> set[str]:
    with closing(sqlite3.connect(base)) as c:
        return {nom for nom, in c.execute("select name from runs where lifecycle_stage = 'active'")}


def travailler_sur(coeurs: list[int]) -> None:
    """Oblige le programme à rester sur ces cœurs. Sinon, Windows passe d'un cœur rapide à un cœur lent."""
    if sys.platform == "win32":
        noyau = ctypes.WinDLL("kernel32")
        noyau.GetCurrentProcess.restype = ctypes.c_void_p
        noyau.SetProcessAffinityMask.argtypes = ctypes.c_void_p, ctypes.c_size_t
        if not noyau.SetProcessAffinityMask(noyau.GetCurrentProcess(), sum(1 << c for c in coeurs)):
            raise OSError("Windows refuse de choisir le cœur")
    else:
        os.sched_setaffinity(0, coeurs)


def coeurs_rapide_et_lent() -> tuple[int, int]:
    """Le processeur du PC a des cœurs rapides, les premiers, et des cœurs lents, les derniers."""
    return 0, os.cpu_count() - 1


def chronometrer(repondre, annonces: list[dict], coeur: int) -> tuple[np.ndarray, dict]:
    """Réponses, et temps d'une annonce sur ce cœur. Le premier appel, plus lent, n'est pas compté."""
    travailler_sur([coeur])
    repondre([annonces[0]])
    sorties, secondes = [], []
    for annonce in annonces:
        debut = time.perf_counter()
        sorties.append(repondre([annonce])[0])
        secondes.append(time.perf_counter() - debut)
    travailler_sur(list(range(os.cpu_count())))
    return np.array(sorties), {"annonces": len(annonces), "moyenne": round(float(np.mean(secondes)), 6),
                               "mediane": round(float(np.median(secondes)), 4),
                               "95_sur_100_sous": round(float(np.quantile(secondes, 0.95)), 4)}


def comparer(vrai: np.ndarray, a: np.ndarray, b: np.ndarray) -> dict:
    """Écart de F1 moyen « A moins B », sa fourchette et le verdict fixé dans les règles."""
    valeur, bas, haut = ecart(vrai, [a], [b])
    return {"ecart": round(valeur, 3), "fourchette": [round(bas, 3), round(haut, 3)], "verdict": juger(bas, haut)}


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Indique le chemin de resultats_fine_tuning.zip")
    annonces, vrai, _ = entrainement()
    ids = [a["idweb"] for a in annonces]
    controle, bonnes, origines, poids = petit_lot()
    with zipfile.ZipFile(sys.argv[1]) as z:
        essais, final = lire_essais(z, ids), json.loads(z.read("final.json"))
        colab = dict(np.load(io.BytesIO(z.read("petit_lot.npz"))))
        f1 = {cle: f1_moyen(vrai, [e["probabilites"].argmax(1)]) for cle, e in essais.items()}
        retenu = choisir(f1, [c["nom"] for c in PETIT["candidats"]], PETIT["perte_acceptee"])
        if retenu != (final["modele"], final["vitesse"]) or final["annonces"] != len(ids):
            sys.exit(f"Le modèle reçu n'est pas celui que les règles désignent : {retenu}")
        if colab["idweb"].tolist() != [a["idweb"] for a in controle]:
            sys.exit("Le contrôle n'a pas été fait sur le petit lot")
        empreinte = ranger(z)

    # Sur les annonces d'entraînement : chaque réponse vient d'un modèle qui n'a pas vu l'annonce.
    caches = essais[retenu]["probabilites"].argmax(1)
    tfidf = np.load(MODELES / "tfidf_validation.npz")
    if tfidf["idweb"].tolist() != ids:
        sys.exit("Relance d'abord : python src/entrainer_tfidf.py")

    # Sur le petit lot, avec un seul cœur, comme sur un petit serveur. Pour finir en deux minutes, le cœur lent
    # reçoit une annonce sur cinq, de la plus courte à la plus longue.
    rapide, lent = coeurs_rapide_et_lent()
    une_sur_cinq = sorted(controle, key=lambda a: len(a["objet"]) + len(a["description"]))[2::5]
    petit, classique = PetitModele(DOSSIER, coeurs=1).probabilites, joblib.load(MODELES / "tfidf.joblib").predict
    probabilites, vitesse = chronometrer(petit, controle, rapide)
    predit_tfidf, vitesse_tfidf = chronometrer(classique, controle, rapide)
    vitesse_lente, vitesse_lente_tfidf = (chronometrer(m, une_sur_cinq, lent)[1] for m in (petit, classique))
    predit = probabilites.argmax(1)
    identiques = float((predit == colab[final["version_gardee"]].argmax(1)).mean())
    if identiques < PETIT["accord_minimum_compresse"]:
        sys.exit(f"Le modèle ne répond pas comme sur Colab : {identiques:.0%} de réponses identiques")
    grand = lire_reponses("petit_lot", "grand_modele")
    predit_grand = en_nombres([grand[a["idweb"]]["categorie"] for a in controle])

    note = noter(bonnes, [predit], origines, poids)
    resultat = {
        "machine_d_entrainement": str(essais[retenu]["machine"]),
        "essais": {f"{nom}, vitesse {v}": {
            "f1_moyen": round(f1[nom, v], 3), "minutes": round(float(e["secondes"]) / 60, 1),
            "f1_par_passage": e["f1_par_passage"].mean(0).round(3).tolist()} for (nom, v), e in essais.items()},
        "final": {**final, "empreinte": empreinte},
        "validation_croisee": {
            "f1_moyen": round(f1[retenu], 3),
            "f1_par_categorie": dict(zip(CODES, f1_par_categorie(vrai, caches).round(3).tolist())),
            "contre_tfidf": comparer(vrai, caches, tfidf["predit"])},
        "petit_lot": {**note, "contre_tfidf": comparer(bonnes, predit, predit_tfidf),
                      "contre_grand_modele": comparer(bonnes, predit, predit_grand)},
        "sur_le_pc": {"reponses_identiques_a_colab": round(identiques, 4),
                      "secondes_par_annonce_avec_un_coeur": {
                          "petit_modele": {"coeur_rapide": vitesse, "coeur_lent": vitesse_lente},
                          "tfidf": {"coeur_rapide": vitesse_tfidf, "coeur_lent": vitesse_lente_tfidf}}},
    }
    (RESULTATS / "08_petit_modele.json").write_text(
        json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({c: x for c, x in resultat.items() if c != "petit_lot"}, ensure_ascii=False, indent=2))
    afficher("Petit modèle, contrôle sur le petit lot", note)
    print("Contre TF-IDF :", resultat["petit_lot"]["contre_tfidf"])
    print("Contre le grand modèle :", resultat["petit_lot"]["contre_grand_modele"])


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
