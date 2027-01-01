"""Vérifie les notes, le moteur de la règle par mots-clés et TF-IDF, sur des annonces inventées."""
import json
from pathlib import Path

import numpy as np
import pytest
from sklearn.metrics import f1_score

from annotation import CATEGORIES
from mots_cles import classer, lire_regle, preparer
from notes import CODES, ecart, en_nombres, f1_moyen, f1_par_categorie, noter, part
from tfidf import joindre, validation_croisee

RACINE = Path(__file__).resolve().parent.parent


def test_f1_identique_a_scikit_learn():
    hasard = np.random.default_rng(1)
    vrai, predit = hasard.integers(0, 6, 80), hasard.integers(0, 5, 80)  # la dernière catégorie n'est jamais prédite
    poids = hasard.random(80)
    attendu = lambda p: f1_score(vrai, predit, labels=range(6), average=None, sample_weight=p, zero_division=0)
    assert f1_par_categorie(vrai, predit) == pytest.approx(attendu(None))
    assert f1_par_categorie(vrai, predit, poids) == pytest.approx(attendu(poids))


def test_noter():
    vrai = en_nombres(["data_ia", "data_ia", "logiciel", "hors_sujet", "hors_sujet"])
    predit = en_nombres(["data_ia", "hors_sujet", "logiciel", "logiciel", "hors_sujet"])
    origines = np.array(["autres_de_l_entree"] * 4 + ["hors_entree"])
    r = noter(vrai, [predit], origines, np.array([1, 1, 1, 5, 1000.0]))
    assert r["rappel_data_ia"] == 0.5
    assert r["precision_de_la_liste"] == r["informatiques_trouvees"] == 0.667
    # Avec les poids : 2 bonnes annonces dans une liste qui en représente 7. Hors entrée, rien n'arrive à l'outil.
    assert r["matinee"]["precision_de_la_liste"] == 0.286 and r["matinee"]["precision_sans_tri"] == 0.375
    assert np.isnan(part(vrai == 0, vrai == 4))  # aucune annonce de cette catégorie


def test_ecart_entre_deux_methodes():
    vrai = np.tile(np.arange(6), 10)
    fausse = np.where(np.arange(60) % 3 == 0, (vrai + 1) % 6, vrai)
    milieu, bas, haut = ecart(vrai, [vrai], [fausse, fausse])
    assert milieu == pytest.approx(1 - f1_moyen(vrai, [fausse])) and 0 < bas < milieu < haut


def regle(ordre: list[str] | None = None, titre: bool = False, **mots) -> tuple:
    return preparer({"ordre": ordre or CODES, "titre_d_abord": titre, "mots": {c: mots.get(c, []) for c in CODES}})


def trouver(objet: str, r: tuple, description: str = "") -> tuple:
    return classer({"objet": objet, "description": description}, r)


def test_regle_mots_et_accents():
    r = regle(logiciel=["Pêche", "bassin de natation"], conseil=["jardin*"])
    assert trouver("PECHE à la ligne", r) == ("logiciel", "peche")
    assert trouver("Deux pêches", r) == ("hors_sujet", None)  # sans « * », seulement le mot exact
    assert trouver("Le jardinage", r) == ("conseil", "jardinage")
    assert trouver("Un bassin de natation couvert", r)[0] == "logiciel"
    # Une expression ne peut pas être à cheval sur le titre et la description.
    assert trouver("Un bassin", r, "de natation")[0] == "hors_sujet"


def test_regle_ordre_et_titre():
    mots = {"logiciel": ["pomme"], "conseil": ["poire"]}
    assert trouver("poire", regle(**mots), "pomme")[0] == "logiciel"
    assert trouver("poire", regle(CODES[::-1], **mots), "pomme")[0] == "conseil"
    assert trouver("poire", regle(titre=True, **mots), "pomme")[0] == "conseil"
    assert trouver("prune", regle(titre=True, **mots), "pomme")[0] == "logiciel"


@pytest.mark.parametrize("texte, message", [
    ('ordre = ["data_ia"', "mal écrit"),
    ('ordre = ["data_ia"]\n[mots]\n', "ordre doit contenir"),
    (f"ordre = {json.dumps(CODES)}\n[mots]\ndata = []\n", r"\[mots\] doit contenir"),
    (f"ordre = {json.dumps(CODES)}\n[mots]\n" + "".join(f'{c} = ["po*mme"]\n' for c in CODES), "à la fin"),
])
def test_regle_mal_ecrite(tmp_path, texte, message):
    fichier = tmp_path / "mots_cles.toml"
    fichier.write_text(texte, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        lire_regle(fichier)


def test_la_vraie_regle_se_lit():
    preparer(lire_regle())


def test_tfidf_apprend_sur_des_annonces_inventees():
    fruits = ["pomme", "poire", "prune", "figue", "melon", "raisin"]
    annonces = [{"objet": f"{fruits[i % 6]} numéro {i}", "description": f"panier de {fruits[i % 6]}"} for i in range(60)]
    assert joindre(annonces[:1], fois=2) == ["pomme numero 0 pomme numero 0 panier de pomme"]
    reglage = {"joindre__kw_args": {"fois": 1}, "regression__alpha": 1, "tfidf__analyzer": "word",
               "tfidf__ngram_range": (1, 1)}
    series, choisis = validation_croisee(annonces, np.arange(60) % 6, coeurs=1, reglage=reglage)
    assert len(series) == 3 and f1_moyen(np.arange(60) % 6, series) == 1
    assert dict(choisis) == {"mots, titre compté 1 fois, alpha = 1": 15}


def test_page_conforme_aux_resultats():
    page = (RACINE / "docs" / "06_methodes_simples.md").read_text(encoding="utf-8")
    lire = lambda nom: json.loads((RACINE / "docs" / "resultats" / nom).read_text(encoding="utf-8"))
    regle, r, lot = lire("06_regle.json"), lire("06_tfidf.json"), lire("05_petit_lot.json")["par_categorie_et_origine"]
    methodes = [regle["premiere"], r["tfidf"], regle["corrigee"]]
    virgule = lambda x: f"{x:.2f}".replace(".", ",")
    pourcents = lambda lecture: " | ".join(f"{lecture(m) * 100:.0f} %" for m in methodes)
    for code, nom in CATEGORIES.items():
        notes = " | ".join(virgule(m["f1_par_categorie"][code]) for m in methodes)
        assert f"| {nom} | {sum(lot[code].values())} | {notes} |" in page
    for m in methodes:
        bas, haut = map(virgule, m["fourchette_f1"])
        assert f"**{virgule(m['f1_moyen'])}** (entre {bas} et {haut})" in page
    assert f"(objectif : 80 %) | {pourcents(lambda m: m['rappel_data_ia'])} |" in page
    assert f"(objectif : 80 %) | {pourcents(lambda m: m['precision_de_la_liste'])} |" in page
    assert f"dans la liste | {pourcents(lambda m: m['informatiques_trouvees'])} |" in page
    assert f"part de la liste vraiment informatique | {pourcents(lambda m: m['matinee']['precision_de_la_liste'])} |" in page
    assert f"marchés informatiques gardés | {pourcents(lambda m: m['matinee']['informatiques_trouvees'])} |" in page
    assert f"« hors sujet » donne {virgule(r['toujours_hors_sujet'])}" in page
    assert "de {} à {} puis {}".format(*map(virgule, r["f1_selon_le_nombre_d_annonces"].values())) in page
    assert f"Sur 15 recherches, {len(r['reglages_choisis_pendant_la_validation'])} réglages différents" in page
    # La règle corrigée a été ajustée sur ces annonces : aucun verdict ne doit être publié pour elle.
    assert regle["premiere"]["verdict"] == "A est à peu près aussi bonne" and "verdict" not in regle["corrigee"]


def test_mots_cles_publies_et_notes():
    """La règle notée est bien celle du dépôt, et elle ne contient pas de mot en double."""
    mots = [m for liste in lire_regle()["mots"].values() for m in liste]
    resume = json.loads((RACINE / "docs" / "resultats" / "06_regle.json").read_text(encoding="utf-8"))
    assert len(mots) == len(set(mots)) == resume["corrigee"]["mots_cles"]
