"""Vérifie l'application : tri, liste, mémoire, service et page. Annonces inventées, aucun appel au BOAMP."""
import io
import json
import subprocess
import sys
import urllib.error
from datetime import date, datetime, timedelta

import numpy as np
import pytest

import liste as module_liste
from affichage import date_limite, ordre, texte_simple
from journee import PARIS
from liste import BoampIndisponible, DateRefusee, Listes, aujourd_hui, sans_doublons
from regles import CATEGORIES, RACINE, REGLES
from trieur import CODES, FICHIER, Trieur, niveau

APPLICATION = REGLES["application"]
MIDI = datetime(2027, 1, 4, 12, tzinfo=PARIS)


@pytest.fixture(scope="session")
def trieur():
    return Trieur()


def avis(numero: int, objet: str = "Refonte du site internet", **autres) -> dict:
    return {"idweb": f"26-{numero}", "objet": objet, "description": "", "acheteur": f"Ville {numero}",
            "date_parution": "2026-12-30", "date_limite": None, "remplace": [], "gardee": True,
            "lien": f"https://www.boamp.fr/pages/avis/?q=idweb:26-{numero}", **autres}


# ---------- Le tri ----------
def test_le_modele_range_des_cas_evidents(trieur):
    titres = {"Tierce maintenance applicative du logiciel de paie": "logiciel", "Test d'intrusion et audit de cybersécurité": "cybersecurite",
              "Hébergement et infogérance des serveurs": "infrastructure", "Fourniture de mobilier de bureau": "hors_sujet"}
    reponses = trieur.ranger([{"objet": t, "description": ""} for t in titres])
    assert [c for c, _ in reponses] == list(titres.values())
    assert all(0 < confiance <= 1 for _, confiance in reponses) and trieur.ranger([]) == []
    assert np.allclose(trieur.probabilites([{"objet": "", "description": ""}]).sum(axis=1), 1)  # une annonce vide ne bloque rien


def test_le_modele_ne_contient_que_des_nombres_et_du_texte():
    with np.load(FICHIER, allow_pickle=False) as m:
        assert {m[c].dtype.kind for c in m.files} == {"U", "f"} and m["coefficients"].shape[0] == len(CODES)


def test_niveaux_de_confiance():
    assert [niveau(x) for x in (0.80, 0.79, 0.50, 0.49)] == ["haute", "moyenne", "moyenne", "basse"]


# ---------- La liste ----------
def test_une_correction_remplace_l_annonce_corrigee():
    corrigee, correction = avis(99998), avis(100001, "Refonte du portail", remplace=["26-99998"])
    republiee = [avis(99999, "Achat de licences", acheteur="Région"), avis(100000, "ACHAT de licences", acheteur="Région")]
    assert {a["idweb"] for a in sans_doublons([correction, corrigee, *republiee])} == {"26-100001", "26-100000"}


@pytest.fixture
def boamp(monkeypatch):
    """Un faux BOAMP : compte les téléchargements, et tombe en panne si on le demande."""
    etat = {"appels": 0, "panne": False, "avis": [
        avis(1), avis(2, "Fourniture de mobilier de bureau"), avis(3, "Voirie", gardee=False),
        avis(4, "Audit de sécurité", lien="https://exemple.fr/piege")]}

    def telecharger(matin, attente):
        etat["appels"] += 1
        if etat["panne"]:
            raise TimeoutError
        return etat["avis"]

    monkeypatch.setattr(module_liste, "avis_du_matin", telecharger)
    return etat


def test_liste_rangee_et_gardee_en_memoire(boamp, trieur):
    listes = Listes(trieur)
    liste = listes.du_matin()
    assert listes.du_matin() is liste and boamp["appels"] == 1
    assert liste["avis_lus"] == 4 and [a["idweb"] for a in liste["annonces"]] == ["26-1", "26-2", "26-4"]
    assert "description" not in liste["annonces"][0]
    assert liste["annonces"][2]["lien"] is None  # seul le site officiel est accepté


def test_panne_du_boamp(boamp, trieur, monkeypatch):
    listes, horloge = Listes(trieur), [1000.0]
    monkeypatch.setattr(module_liste.time, "monotonic", lambda: horloge[0])
    boamp["panne"] = True
    with pytest.raises(BoampIndisponible):
        listes.du_matin()
    boamp["panne"] = False
    assert not listes.du_matin()["ancienne"]
    boamp["panne"], horloge[0] = True, horloge[0] + 60 * APPLICATION["minutes_en_memoire"] + 1
    assert listes.du_matin()["ancienne"] and boamp["appels"] == 3
    assert listes.du_matin()["ancienne"] and boamp["appels"] == 3  # le BOAMP n'est pas redemandé à chaque visite
    boamp["panne"], horloge[0] = False, horloge[0] + module_liste.PAUSE_APRES_PANNE + 1
    assert not listes.du_matin()["ancienne"]


@pytest.mark.parametrize("decalage", [1, -APPLICATION["jours_visibles"] - 1])
def test_date_refusee(boamp, trieur, decalage):
    with pytest.raises(DateRefusee):
        Listes(trieur).du_matin(aujourd_hui() + timedelta(days=decalage))
    assert boamp["appels"] == 0


def test_hors_sujet_peu_sur_a_verifier():
    seuil = APPLICATION["seuil_a_verifier"]
    a_verifier = lambda c, x: module_liste.presenter(avis(1), c, x)["a_verifier"]
    assert a_verifier("hors_sujet", seuil - 0.01) and not a_verifier("hors_sujet", seuil)
    assert not a_verifier("logiciel", 0.3)  # déjà proposée


# ---------- L'écriture ----------
@pytest.mark.parametrize("limite, attendu", [
    ("2027-01-22T18:00+01:00", "À rendre avant le 22 janvier 2027 à 18 h (dans 18 jours)"),
    ("2027-01-05T12:30+01:00", "À rendre avant le 5 janvier 2027 à 12 h 30 (demain)"),
    ("2027-01-04T17:00+01:00", "À rendre avant le 4 janvier 2027 à 17 h (aujourd'hui)"),
    ("2026-12-01T12:00+01:00", "Date limite passée (1er décembre 2026) : à vérifier sur l'annonce officielle"),
    (None, "Date limite : voir l'annonce officielle"),
])
def test_date_limite(limite, attendu):
    assert date_limite(limite, MIDI) == attendu


def test_ordre_d_affichage():
    dates = ["2026-12-01T12:00+01:00", None, "2027-02-01T12:00+01:00", "2027-01-05T12:00+01:00"]
    assert sorted(dates, key=lambda d: ordre(d, MIDI)) == [dates[3], dates[2], None, dates[0]]


def test_un_titre_ne_peut_pas_ajouter_de_lien():
    assert texte_simple("Lot [1](https://exemple.fr)\n*urgent*") == r"Lot \[1\]\(https\:\/\/exemple\.fr\) \*urgent\*"
    assert texte_simple("L’usine « AMETYS » – phase 2") == "L’usine « AMETYS » – phase 2"


# ---------- Le service ----------
@pytest.fixture
def client(boamp):
    from fastapi.testclient import TestClient

    import service
    with TestClient(service.app) as c:
        yield c


def test_service(client, boamp):
    assert client.get("/sante").json() == {"etat": "prêt"}
    r = client.get("/annonces")
    assert r.status_code == 200 and len(r.json()["annonces"]) == 3 and r.json()["matin"] == aujourd_hui().isoformat()
    assert client.get("/annonces?matin=2020-01-01").status_code == client.get("/annonces?matin=demain").status_code == 422
    boamp["panne"] = True
    r = client.get(f"/annonces?matin={aujourd_hui() - timedelta(days=1)}")
    assert r.status_code == 503 and "BOAMP" in r.json()["detail"]


# ---------- La page ----------
def ouvrir_la_page():
    from streamlit.testing.v1 import AppTest
    return AppTest.from_file(str(RACINE / "app" / "page.py"), default_timeout=30).run()


@pytest.fixture
def sans_memoire():
    import streamlit as st
    st.cache_resource.clear()


def test_page_sans_service(boamp, sans_memoire, monkeypatch):
    monkeypatch.delenv("ADRESSE_SERVICE", raising=False)
    boamp["avis"].append(avis(5, "Renouvellement de licences Google Workspace", date_limite="2040-01-22T18:00+01:00"))
    page = ouvrir_la_page()
    textes = " ".join(m.value for m in page.markdown)
    assert not page.exception and not page.error
    assert "Refonte du site internet" in textes and "q=idweb:26-1)" in textes and "exemple.fr" not in textes
    assert any(s.value.startswith("Marchés proposés") for s in page.subheader)
    assert any("5 avis de marché lus" in c.value for c in page.caption)


def test_page_montre_une_panne_sans_code(boamp, sans_memoire, monkeypatch):
    monkeypatch.delenv("ADRESSE_SERVICE", raising=False)
    boamp["panne"] = True
    page = ouvrir_la_page()
    assert not page.exception and "BOAMP ne répond pas" in page.error[0].value and page.button[0].label == "Réessayer"


def test_page_par_le_service(monkeypatch):
    monkeypatch.setenv("ADRESSE_SERVICE", "http://service.exemple.fr/")
    annonce = module_liste.presenter(avis(7), "data_ia", 0.9)
    recue = {"depuis": "2026-12-31", "avis_lus": 94, "prepare_a": "2027-01-01T08:00+01:00", "ancienne": True, "annonces": [annonce]}
    demandes = []
    monkeypatch.setattr(urllib.request, "urlopen", lambda a, timeout: demandes.append(a) or io.BytesIO(json.dumps(recue).encode()))
    page = ouvrir_la_page()
    assert demandes == [f"http://service.exemple.fr/annonces?matin={aujourd_hui()}"]
    assert not page.exception and "dernière reçue" in page.warning[0].value
    assert any(CATEGORIES["data_ia"] in m.value and "Confiance haute" in m.value for m in page.markdown)

    def panne(adresse, timeout):
        raise urllib.error.URLError("arrêté")
    monkeypatch.setattr(urllib.request, "urlopen", panne)
    assert "service de tri ne répond pas" in ouvrir_la_page().error[0].value


# ---------- Les chiffres publiés ----------
def test_seuil_et_confiance_mesures():
    bilan = json.loads((RACINE / "docs" / "resultats" / "10_confiance.json").read_text(encoding="utf-8"))
    croisee = bilan["validation_croisee"]
    assert bilan["seuil_a_verifier"] == APPLICATION["seuil_a_verifier"]
    assert croisee["dont_montres_a_verifier"] / croisee["marches_caches_a_tort"] >= APPLICATION["part_des_caches_a_montrer"]
    page = (RACINE / "app" / "page.py").read_text(encoding="utf-8")
    sur_10 = {n: round(10 * x["reponses_justes"]) for n, x in bilan["test"]["niveaux"].items()}
    assert f"JUSTES_SUR_10 = {json.dumps(sur_10)}" in page


def test_tableaux_de_la_page_de_documentation():
    page = (RACINE / "docs" / "10_application.md").read_text(encoding="utf-8")
    bilan = json.loads((RACINE / "docs" / "resultats" / "10_confiance.json").read_text(encoding="utf-8"))
    croisee, test = bilan["validation_croisee"], bilan["test"]
    pourcent = lambda x: f"{100 * x:.0f} %"
    for debut, n in (("Haute, 0,80 ou plus", "haute"), ("Moyenne, de 0,50 à 0,80", "moyenne"), ("Basse, moins de 0,50", "basse")):
        assert (f"| {debut} | {pourcent(test['niveaux'][n]['part_des_annonces'])} | {pourcent(croisee['niveaux'][n]['reponses_justes'])} | "
                f"{pourcent(test['niveaux'][n]['reponses_justes'])} |") in page
    for debut, lot in (("Entraînement, pour choisir le seuil", croisee), ("Petit lot, contrôle", bilan["petit_lot"]), ("Test, contrôle", test)):
        assert f"| {debut} | {lot['marches_caches_a_tort']} | {lot['dont_montres_a_verifier']} |" in page
    assert f"sous **{bilan['seuil_a_verifier']}**".replace(".", ",") in page
    assert f"{pourcent(test['a_verifier_vraiment_informatiques'])} d'entre elles étaient vraiment informatiques" in page


def test_la_page_reste_legere():
    """Ni DuckDB, qui sert à l'étude, ni scikit-learn, qui sert au tri, ne se chargent avec la page seule."""
    code = "import sys; sys.path.insert(0, 'src'); import affichage, liste; print({'duckdb', 'sklearn'} & set(sys.modules))"
    assert subprocess.run([sys.executable, "-c", code], cwd=RACINE, capture_output=True, text=True, check=True).stdout.strip() == "set()"


def test_bibliotheques_attendues():
    from verifier_poste import bibliotheques_attendues
    assert {"streamlit", "fastapi", "pytest", "duckdb"} <= set(bibliotheques_attendues())


def test_une_erreur_imprevue_ne_montre_pas_le_code(boamp, sans_memoire, monkeypatch):
    monkeypatch.delenv("ADRESSE_SERVICE", raising=False)
    monkeypatch.setattr(Listes, "du_matin", lambda self, matin: {})  # une liste sans aucune de ses cases
    page = ouvrir_la_page()
    assert not page.exception and [e.value for e in page.error] == ["Un problème est survenu. Réessaie dans quelques minutes."]
