"""Vérifie le tirage, l'enregistrement des réponses et le calcul d'accord, sur des annonces inventées."""
import json
import random
from datetime import date

import pytest
from sklearn.metrics import cohen_kappa_score

import annotation
from accord import desaccords, fourchette, kappa
from annotation import (CATEGORIES, empreinte_du_guide, enregistrer, lire_lot, lire_reponses, premiere_sans_reponse,
                        raison_du_verrou)
from contenu import masquer
from regles import REGLES
from tirer_lot import cas_du_guide, choisir_candidates, empreinte, repartir


def annonce(idweb: str, jour: date, objet: str, lie: list[str] | None = None) -> dict:
    return {"idweb": idweb, "objet": objet, "nomacheteur": "Ville inventée", "contractfolderid": None,
            "annonce_lie": lie, "dateparution": jour}


DEBUT, FIN = date(2026, 1, 1), date(2026, 7, 1)


def test_un_marche_ancien_n_entre_pas_dans_le_lot():
    fiches = [annonce("25-1", date(2025, 12, 20), "Site"), annonce("26-1", date(2026, 1, 5), "Site corrigé", ["25-1"]),
              annonce("26-2", date(2026, 2, 1), "Réseau"), annonce("26-3", date(2026, 7, 2), "Logiciel")]
    assert [a["idweb"] for a in choisir_candidates(fiches, fiches, DEBUT, FIN, set())] == ["26-2"]


def test_une_seule_annonce_par_marche_et_exemples_exclus():
    fiches = [annonce("26-1", date(2026, 1, 5), "Site"), annonce("26-2", date(2026, 1, 9), "Site corrigé", ["26-1"]),
              annonce("26-3", date(2026, 3, 1), "Réseau"), annonce("26-4", date(2026, 3, 9), "Réseau")]
    assert [a["idweb"] for a in choisir_candidates(fiches, fiches, DEBUT, FIN, set())] == ["26-1", "26-3"]
    # 26-4 est un exemple du guide : tout son groupe est exclu, donc 26-3 aussi.
    assert [a["idweb"] for a in choisir_candidates(fiches, fiches, DEBUT, FIN, {"26-4"})] == ["26-1"]


def test_repartir():
    entree = [{"idweb": f"e{i}"} for i in range(40)]
    hors = [{"idweb": f"h{i}"} for i in range(30)]
    notes = {"data_ia": [i / 40 for i in range(40)], "cybersecurite": [1 - i / 40 for i in range(40)]}
    effectifs = {"proches_data_ia": 5, "proches_cybersecurite": 4, "autres_de_l_entree": 10, "hors_entree": 6}
    choix = repartir(entree, hors, notes, effectifs, random.Random(1))
    origines = {o: {a["idweb"] for a in choix if a["origine"] == o} for o in effectifs}
    assert {o: len(x) for o, x in origines.items()} == effectifs
    assert len({a["idweb"] for a in choix}) == 25  # aucune annonce tirée deux fois
    assert origines["proches_data_ia"] == {"e35", "e36", "e37", "e38", "e39"}
    assert origines["proches_cybersecurite"] == {"e0", "e1", "e2", "e3"}
    # Les poids additionnés redonnent toutes les annonces de départ.
    assert sum(a["poids"] for a in choix) == pytest.approx(70)
    assert repartir(entree, hors, notes, effectifs, random.Random(1)) == choix  # même graine, même tirage


def test_empreinte():
    assert empreinte(["b", "a"]) == empreinte(["a", "b"]) != empreinte(["a", "c"])


def test_exemples_du_guide_reperes():
    assert "26-14407" in cas_du_guide()


def test_caracteres_codes_deux_fois():
    assert masquer("Gamme &amp;quot;essentielle&amp;quot;") == 'Gamme "essentielle"'
    assert masquer("Écrire à a.durand&#64;exemple.fr") == "Écrire à [e-mail]"


@pytest.fixture
def dossier(tmp_path):
    for lot, n in (("petit_lot", 2), ("test", 3)):
        (tmp_path / f"{lot}.jsonl").write_text("".join(json.dumps(
            {"idweb": f"{lot}-{i}", "objet": "Titre", "description": "Texte", "double": lot == "test" and i == 1}) + "\n"
            for i in range(n)), encoding="utf-8")
    return tmp_path


def test_enregistrer_puis_corriger(dossier):
    enregistrer("petit_lot", "personne_1", "petit_lot-0", "conseil", True, "règle\nqui manque, ici", dossier)
    enregistrer("petit_lot", "personne_1", "petit_lot-0", "logiciel", False, "", dossier)
    enregistrer("petit_lot", "personne_1", "petit_lot-1", "data_ia", True, "règle\nqui manque, ici", dossier)
    r = lire_reponses("petit_lot", "personne_1", dossier)
    assert r["petit_lot-0"]["categorie"] == "logiciel" and not r["petit_lot-0"]["hesitation"]
    assert r["petit_lot-1"]["note"] == "règle qui manque, ici"
    assert premiere_sans_reponse(lire_lot("petit_lot", dossier=dossier), r) is None
    with pytest.raises(ValueError):
        enregistrer("petit_lot", "personne_1", "petit_lot-0", "inconnue", dossier=dossier)


def test_la_deuxieme_personne_ne_voit_que_les_annonces_en_double(dossier):
    assert [a["idweb"] for a in lire_lot("test", "personne_2", dossier)] == ["test-1"]
    assert len(lire_lot("test", "personne_1", dossier)) == 3


def etiqueter_le_petit_lot(dossier) -> None:
    for i in range(2):
        enregistrer("petit_lot", REGLES["accord"]["petit_lot_etiquete_par"], f"petit_lot-{i}", "conseil", True,
                    "note de l'IA", dossier)


def test_le_test_reste_ferme_jusqu_au_guide_fige(dossier, tmp_path):
    guide = tmp_path / "guide.md"
    guide.write_text("version finale", encoding="utf-8")
    verrou = lambda fige: raison_du_verrou(dossier, guide, fige)
    assert "quand le petit lot" in verrou(empreinte_du_guide(guide))
    etiqueter_le_petit_lot(dossier)
    assert "figé" in verrou("")
    assert verrou(empreinte_du_guide(guide)) is None
    guide.write_text("version changée", encoding="utf-8")
    assert "a changé" in verrou("ancienne empreinte")


def test_memes_categories_que_le_cahier_des_charges():
    cahier = (annotation.RACINE / "docs" / "03_cahier_des_charges.md").read_text(encoding="utf-8")
    assert all(f"| {nom} | `{code}` |" in cahier for code, nom in CATEGORIES.items())
    assert REGLES["guide"]["empreinte"] == empreinte_du_guide()  # le guide figé n'a pas changé


def test_kappa():
    a = ["x", "x", "y", "y", "z", "z", "x", "y"]
    b = ["x", "y", "y", "y", "z", "x", "x", "y"]
    assert kappa(a, b) == pytest.approx(cohen_kappa_score(a, b))
    assert kappa(a, a) == 1
    assert desaccords(a, b) == [(("x", "y"), 1), (("x", "z"), 1)]
    bas, haut = fourchette(a * 10, b * 10, tirages=300)
    assert bas < kappa(a, b) < haut


@pytest.fixture
def page(dossier, monkeypatch):
    """La vraie page, ouverte sans navigateur, sur les annonces inventées."""
    from streamlit.testing.v1 import AppTest

    for fonction in (annotation.lire_lot, annotation.lire_reponses, annotation.enregistrer, annotation.raison_du_verrou):
        monkeypatch.setattr(fonction, "__defaults__",
                            tuple(dossier if d == annotation.ANNOTATION else d for d in fonction.__defaults__))
    return AppTest.from_file(str(annotation.RACINE / "app" / "annoter.py"), default_timeout=30)


@pytest.fixture
def page_ouverte(page, dossier):
    etiqueter_le_petit_lot(dossier)
    return page.run()


def bouton(page, texte: str):
    return next(b for b in page.button if b.label == texte)


def test_page_enregistre_et_avance(page_ouverte, dossier):
    page = page_ouverte
    assert not page.exception
    page.checkbox[0].check()
    page.text_input[0].input("aucune règle")
    page = bouton(page, "Conseil et assistance").click().run()
    assert not page.exception
    r = lire_reponses("test", "personne_1", dossier)
    assert r == {"test-0": {"idweb": "test-0", "categorie": "conseil", "hesitation": "oui", "note": "aucune règle"}}
    assert any("Annonce 2 sur 3" in c.value for c in page.caption)
    assert not page.checkbox[0].value  # l'hésitation ne passe pas à l'annonce suivante

    page = bouton(page, "Data et IA").click().run()
    page = bouton(page, "Annonce précédente").click().run()
    assert [b.label for b in page.button if b.proto.type == "primary"] == ["Data et IA"]
    page = bouton(page, "Annonce précédente").click().run()
    assert [b.label for b in page.button if b.proto.type == "primary"] == ["Conseil et assistance"]
    assert page.checkbox[0].value and page.text_input[0].value == "aucune règle"
    assert len(lire_reponses("test", "personne_1", dossier)) == 2


def test_page_fermee_sans_petit_lot_etiquete(page):
    page = page.run()
    assert not page.exception and "petit lot" in page.info[0].value
    assert not [b for b in page.button if b.label in CATEGORIES.values()]


def test_page_ne_montre_ni_l_origine_ni_les_autres_reponses(page_ouverte, dossier):
    code = (annotation.RACINE / "app" / "annoter.py").read_text(encoding="utf-8")
    assert "_origine" not in code and "poids" not in code and "modele" not in code
    # La première personne a déjà répondu : la deuxième ne doit voir aucun bouton mis en avant, ni l'hésitation, ni la note.
    enregistrer("test", "personne_1", "test-1", "conseil", True, "première note", dossier)
    page = page_ouverte.sidebar.radio[0].set_value("personne_2").run()
    assert not page.exception and any("Annonce 1 sur 1" in c.value for c in page.caption)
    assert not page.checkbox[0].value and page.text_input[0].value == ""
    assert [b.label for b in page.button if b.proto.type == "primary"] == []
    assert lire_reponses("test", "personne_2", dossier) == {}


def test_page_de_documentation_conforme_au_petit_lot():
    page = (annotation.RACINE / "docs" / "05_annotation.md").read_text(encoding="utf-8")
    r = json.loads((annotation.RACINE / "docs" / "resultats" / "05_petit_lot.json").read_text(encoding="utf-8"))
    total = 0
    for code, origines in r["par_categorie_et_origine"].items():
        n = list(origines.values())
        assert f"| {CATEGORIES[code]} | {' | '.join(map(str, n))} | {sum(n)} |" in page
        total += sum(n)
    assert total == r["annonces"] == 150
    assert f"{r['hesitations']} annonces ont été marquées comme hésitantes" in page


@pytest.mark.parametrize("lot, nom", [("petit_lot", "05_annotation"), ("test", "05_annotation"),
                                      ("entrainement", "07_donnees_entrainement")])
def test_page_de_documentation_conforme_au_tirage(lot, nom):
    page = (annotation.RACINE / "docs" / f"{nom}.md").read_text(encoding="utf-8")
    r = json.loads((annotation.RACINE / "docs" / "resultats" / "05_tirage.json").read_text(encoding="utf-8"))[lot]
    tires, espace = r["annonces_tirees"], lambda n: f"{n:,}".replace(",", " ")
    assert tires == REGLES["tirage"][lot]
    data, cyber = tires["proches_data_ia"], tires["proches_cybersecurite"]
    reste = r["dans_l_entree"] - data - cyber
    for disponibles, n, poids in (
        (r["dans_l_entree"], data, "1"), (r["dans_l_entree"] - data, cyber, "1"),
        (reste, tires["autres_de_l_entree"], f"{reste / tires['autres_de_l_entree']:.1f}"),
        (r["hors_entree"], tires["hors_entree"], f"{r['hors_entree'] / tires['hors_entree']:,.1f}"),
    ):
        ligne = f"| {espace(disponibles)} | {n} | {poids.replace(',', ' ').replace('.', ',')} |"
        assert ligne in page, ligne
    assert f"{espace(r['avis_de_la_periode'])} avis" in page
    assert f"{espace(r['marches_apparus_dans_la_periode'])} nouveaux marchés" in page
