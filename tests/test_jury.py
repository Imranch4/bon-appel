"""Vérifie le jury de trois IA, sur des réponses et des codes inventés."""
import json

import pytest

import jury
from annotation import CATEGORIES
from jury import JURES, comparer_aux_acheteurs, lire_jure, majorite, preparer, sens_du_code
from regles import REGLES


def test_majorite():
    assert majorite(["conseil"] * 3) == ("conseil", "unanimité")
    assert majorite(["conseil", "logiciel", "logiciel"]) == ("logiciel", "majorité")
    # Trois réponses différentes : le premier juré décide.
    assert majorite(["conseil", "logiciel", "data_ia"]) == ("conseil", "aucune majorité")


def test_sens_du_code_de_l_acheteur():
    assert sens_du_code("48730000") == "cybersecurite"  # plus précis que 48, « logiciel »
    assert sens_du_code("48822000") == "infrastructure" and sens_du_code("48900000") == "logiciel"
    assert sens_du_code("72000000") is None and sens_du_code(None) is None  # trop vague ou absent
    assert sens_du_code("45210000") == "hors_sujet"  # travaux de construction
    assert sens_du_code("30190000") is None  # fournitures de bureau et informatique mélangées
    assert set(jury.CODES_ACHETEURS.values()) - {None} <= set(CATEGORIES)


def test_comparer_aux_acheteurs():
    r = comparer_aux_acheteurs(["logiciel", "hors_sujet", "conseil", "hors_sujet", "logiciel"],
                               ["48000000", "45000000", "72000000", None, "45000000"])
    assert (r["codes_assez_precis"], r["meme_categorie"]) == (3, 2)
    assert (r["codes_pour_informatique_ou_non"], r["meme_reponse_informatique"]) == (4, 3)


@pytest.fixture
def lot_invente(tmp_path, monkeypatch):
    annonces = [{"idweb": f"26-{i}", "objet": f"Titre {i}", "description": "Texte", "double": False} for i in range(1, 121)]
    monkeypatch.setattr(jury, "JURY", tmp_path / "jury")
    monkeypatch.setattr(jury, "lire_lot", lambda lot: annonces)
    monkeypatch.setattr(jury, "raison_du_verrou", lambda: None)
    return tmp_path / "jury"


def test_preparer_un_dossier_par_jure(lot_invente):
    preparer()
    lu = {j: "".join((lot_invente / j / f"annonces_{k}.txt").read_text(encoding="utf-8") for k in (1, 2, 3)) for j in JURES}
    for texte in lu.values():
        assert texte.count("=== ANNONCE ") == 120
        assert "26-" not in texte  # le numéro BOAMP permettrait de retrouver l'annonce en ligne
    assert len(set(lu.values())) == len(JURES)  # chacun a son ordre
    with pytest.raises(FileExistsError):
        preparer()  # n'écrase jamais le travail d'un juré


def test_reponses_incompletes_refusees(lot_invente):
    dossier = lot_invente / "opus"
    dossier.mkdir(parents=True)
    ecrire = lambda lignes: (dossier / "reponses_1.csv").write_text("numero,categorie,doute\n" + lignes, encoding="utf-8")
    ecrire("2,conseil,oui\n1,logiciel,non\n")
    assert [r["categorie"] for r in lire_jure("opus", 2)] == ["logiciel", "conseil"]
    with pytest.raises(ValueError, match="manque"):
        lire_jure("opus", 3)
    ecrire("1,logiciel,non\n1,conseil,non\n")
    with pytest.raises(ValueError, match="double"):
        lire_jure("opus", 2)
    ecrire("1,logiciel,non\n2,autre,non\n")
    with pytest.raises(ValueError, match="inconnues"):
        lire_jure("opus", 2)


def test_regles_du_jury():
    assert len(JURES) == len(set(JURES)) == 3
    assert REGLES["jury"]["kappa_minimum"] == REGLES["accord"]["kappa_minimum"]


def test_page_conforme_au_jury():
    page = (jury.RESULTATS.parent / "05_annotation.md").read_text(encoding="utf-8")
    r = json.loads((jury.RESULTATS / "05_jury.json").read_text(encoding="utf-8"))
    virgule = lambda x: f"{x:.2f}".replace(".", ",")
    assert r["annonces"] == 300 and sum(r["decisions"].values()) == 300
    assert f"{r['decisions']['unanimité']} réponses unanimes sur 300" in page
    assert r["kappa_moyen"] >= REGLES["jury"]["kappa_minimum"] and f"Kappa moyen : {virgule(r['kappa_moyen'])}" in page
    for k, bas, haut in r["kappa_par_paire"].values():
        assert f"| {virgule(k)} | {virgule(bas)} à {virgule(haut)} |" in page
    a = r["acheteurs"]
    assert (f"| {a['codes_pour_informatique_ou_non']} | {a['meme_reponse_informatique']} | "
            f"{virgule(a['kappa_informatique'])} |") in page
    assert f"| {a['codes_assez_precis']} | {a['meme_categorie']} | {virgule(a['kappa_categorie'])} |" in page
    for code, origines in r["par_categorie_et_origine"].items():
        n = list(origines.values())
        assert f"| {CATEGORIES[code]} | {' | '.join(map(str, n))} | {sum(n)} |" in page
        assert sum(n) >= REGLES["jugement"]["cas_minimum_par_categorie"]
