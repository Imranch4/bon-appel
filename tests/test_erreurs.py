"""Vérifie la lecture des erreurs : tirage, conséquences, enregistrement et page. Annonces inventées."""
import json

import pytest

import analyser_erreurs
from analyser_erreurs import (compter_consequences, consequence, enregistrer_cause, lire_causes, mots_decisifs,
                              tirer_erreurs)
from annotation import RACINE, enregistrer
from evaluer import METHODES
from notes import CODES
from regles import REGLES

VERIFICATIONS = json.loads((RACINE / "docs" / "resultats" / "09_verifications.json").read_text(encoding="utf-8"))


def test_tirage_de_30_erreurs_toujours_le_meme():
    resultats = analyser_erreurs.lire_resultats()
    tirees = tirer_erreurs(resultats)
    assert len(tirees) == len({e["idweb"] for e in tirees}) == REGLES["erreurs"]["nombre"] == 30
    assert tirees == tirer_erreurs(resultats)
    assert all(any(e[m] != e["etiquette"] for m in analyser_erreurs.MODELES_COMPARES) for e in tirees)


def test_consequences():
    assert consequence("data_ia", "data_ia") == "Bonne réponse"
    assert consequence("data_ia", "hors_sujet") == "Marché manqué"
    assert consequence("hors_sujet", "data_ia") == "Annonce inutile"
    assert consequence("data_ia", "logiciel") == "Mauvaise catégorie"


def test_nombres_d_erreurs_publies():
    resultats, publie = analyser_erreurs.lire_resultats(), VERIFICATIONS["erreurs"]
    assert compter_consequences(resultats) == publie["consequences"]
    fausses = [sum(r[m] != r["etiquette"] for m in analyser_erreurs.MODELES_COMPARES) for r in resultats]
    assert (sum(f > 0 for f in fausses), sum(f == 3 for f in fausses)) == (
        publie["au_moins_un_modele_faux"], publie["les_trois_faux"])
    page = (RACINE / "docs" / "09_evaluation.md").read_text(encoding="utf-8")
    assert f"se trompe sur {publie['au_moins_un_modele_faux']} annonces" in page
    assert f"se trompent sur {publie['les_trois_faux']} d'entre elles" in page


def test_enregistrer_et_remplacer_une_cause(tmp_path):
    enregistrer_cause("26-1", "deux_sujets", "site  et\nhébergement", tmp_path)
    enregistrer_cause("26-2", "autre", dossier=tmp_path)
    enregistrer_cause("26-1", "mot_trompeur", dossier=tmp_path)
    assert lire_causes(tmp_path) == {"26-1": {"idweb": "26-1", "cause": "mot_trompeur", "note": ""},
                                     "26-2": {"idweb": "26-2", "cause": "autre", "note": ""}}
    with pytest.raises(ValueError, match="cause inconnue"):
        enregistrer_cause("26-3", "hasard", dossier=tmp_path)


@pytest.fixture
def page(tmp_path, monkeypatch):
    """La vraie page, ouverte sans navigateur, avec deux erreurs inventées."""
    import annotation
    from streamlit.testing.v1 import AppTest

    lignes = [{"idweb": f"test-{i}", "etiquette": "logiciel", **{m: "hors_sujet" for m in METHODES}} for i in range(2)]
    (tmp_path / "test.jsonl").write_text("".join(json.dumps(
        {"idweb": l["idweb"], "objet": "Titre *inventé*", "description": "Texte", "double": False}) + "\n" for l in lignes),
        encoding="utf-8")
    for l in lignes:
        enregistrer("test", "jury", l["idweb"], "logiciel", note="unanimité", dossier=tmp_path)
    for module in (annotation, analyser_erreurs):
        monkeypatch.setattr(module, "ANNOTATION", tmp_path)
    for f in (annotation.lire_lot, annotation.lire_reponses, analyser_erreurs.lire_causes, analyser_erreurs.enregistrer_cause):
        monkeypatch.setattr(f, "__defaults__", tuple(tmp_path if d == RACINE / "data" / "annotation" else d for d in f.__defaults__))
    monkeypatch.setattr(analyser_erreurs, "lire_resultats", lambda: lignes)
    return AppTest.from_file(str(RACINE / "app" / "erreurs.py"), default_timeout=30).run()


def bouton(page, texte: str):
    return next(b for b in page.button if b.label == texte)


def test_page_lit_les_erreurs_puis_garde_le_choix(page, tmp_path):
    assert not page.exception and any("Développement logiciel" in m.value for m in page.markdown)
    page.text_input[0].input("le mot inventé")
    page = bouton(page, "Un mot trompe la méthode").click().run()
    assert not page.exception and any("Erreur 2 sur 2" in c.value for c in page.caption)
    assert [(c["cause"], c["note"]) for c in lire_causes(tmp_path).values()] == [("mot_trompeur", "le mot inventé")]
    page = bouton(page, "Autre, ou je ne sais pas").click().run()
    assert not page.exception and [s.value for s in page.subheader] == ["Bilan", "Choix final"] and not page.info
    assert bouton(page, "Enregistrer mon choix").disabled  # il faut une méthode et une raison
    page.radio[0].set_value("tfidf")
    page = page.text_area[0].input("Parce que.").run()
    page = bouton(page, "Enregistrer mon choix").click().run()
    assert not page.exception
    assert json.loads((tmp_path / "choix_final.json").read_text(encoding="utf-8")) == {"methode": "tfidf", "raison": "Parce que."}


def test_mot_decisif():
    """Une fausse méthode qui répond « cybersécurité » dès qu'elle lit « sécurité »."""
    repondre = lambda lot: [CODES.index("cybersecurite" if "sécurité" in (a["objet"] + a["description"]).lower() else "hors_sujet")
                            for a in lot]
    annonce = {"objet": "Sécurité incendie", "description": "Rondes de sécurité du bâtiment"}
    assert mots_decisifs(annonce, "hors_sujet", repondre) == ["sécurité"]
    assert mots_decisifs(annonce, "logiciel", repondre) == []
    assert mots_decisifs({"objet": "", "description": ""}, "logiciel", repondre) == []


def test_bilan_publie_coherent():
    bilan = json.loads((RACINE / "docs" / "resultats" / "09_erreurs.json").read_text(encoding="utf-8"))
    assert sum(bilan["causes"].values()) == bilan["annonces"] == REGLES["erreurs"]["nombre"]
    assert set(bilan["causes"]) == set(analyser_erreurs.CAUSES)
    tirees = {e["idweb"]: e for e in tirer_erreurs(analyser_erreurs.lire_resultats())}
    attendus = {(i, m) for i, e in tirees.items() for m in ("tfidf", "petit_modele") if e[m] != e["etiquette"]}
    assert {(d["idweb"], d["methode"]) for d in bilan["details"]} == attendus
    assert len(attendus) == bilan["erreurs_de_tfidf_et_du_petit_modele"]
    assert sum(bool(d["mots"]) for d in bilan["details"]) == bilan["corrigees_sans_un_mot"]
