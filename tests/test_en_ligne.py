"""Vérifie le grand modèle en ligne, sans rien envoyer : le service est remplacé par de fausses réponses."""
import io
import json
import urllib.error

import pytest

import grand_modele_en_ligne as en_ligne

annonce = lambda i, texte="Texte": {"idweb": f"26-{i}", "objet": f"Titre {i}", "description": texte}


@pytest.fixture
def service(monkeypatch):
    """Un faux service : garde les demandes reçues et renvoie les réponses prévues, dans l'ordre."""
    demandes, prevues, pauses, attentes = [], [], [], {}

    def ouvrir(demande, timeout):
        assert demande.get_header("Authorization") == "Bearer cle-inventee"
        demandes.append(json.loads(demande.data))
        reponse = prevues.pop(0) if prevues else "conseil"
        if isinstance(reponse, int):
            raise urllib.error.HTTPError(demande.full_url, reponse, "erreur", attentes, None)
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps({"categorie": reponse})}}],
                                      "usage": {"prompt_tokens": 2700}}).encode())

    monkeypatch.setattr(en_ligne.urllib.request, "urlopen", ouvrir)
    monkeypatch.setattr(en_ligne.time, "sleep", pauses.append)
    monkeypatch.setenv("CLE_GRAND_MODELE", "cle-inventee")
    return demandes, prevues, pauses, attentes


def test_s_arrete_sans_cle(tmp_path, monkeypatch):
    monkeypatch.delenv("CLE_GRAND_MODELE", raising=False)
    fichier = tmp_path / ".env"
    with pytest.raises(SystemExit, match="CLE_GRAND_MODELE"):
        en_ligne.lire_cle(fichier)
    fichier.write_text("HF_TOKEN=\nCLE_GRAND_MODELE = abc\n", encoding="utf-8")
    assert en_ligne.lire_cle(fichier) == "abc"


def test_contacts_masques_et_guide_envoye(service):
    demandes = service[0]
    r = en_ligne.ranger(annonce(1, "Écrire à jean@exemple.fr ou au 01 23 45 67 89"))
    assert r["categorie"] == "conseil" and r["morceaux_lus"] == 2700
    systeme, question = (m["content"] for m in demandes[0]["messages"])
    assert "jean" not in question and "01 23" not in question and "[e-mail]" in question
    assert systeme == en_ligne.consigne() and demandes[0]["temperature"] == 0


def test_attend_puis_recommence_si_le_service_est_occupe(service):
    demandes, prevues, pauses, attentes = service
    prevues += [429, 503, "logiciel"]
    assert en_ligne.ranger(annonce(1))["categorie"] == "logiciel" and len(demandes) == 3 and pauses == [10, 10]
    prevues += [400]  # une demande mal écrite ne se répare pas en attendant
    with pytest.raises(urllib.error.HTTPError):
        en_ligne.ranger(annonce(2))
    prevues += [429] * en_ligne.ESSAIS
    with pytest.raises(urllib.error.HTTPError):
        en_ligne.ranger(annonce(3))
    # Le service demande d'attendre un an : le programme s'arrête tout de suite.
    pauses.clear()
    attentes["retry-after"] = "31480025"
    prevues[:] = [429]
    with pytest.raises(urllib.error.HTTPError):
        en_ligne.ranger(annonce(4))
    assert pauses == []


def test_categorie_inconnue_refusee(service):
    service[1].append("jardinage")
    with pytest.raises(ValueError, match="jardinage"):
        en_ligne.ranger(annonce(1))


def test_reprend_apres_une_coupure(service, tmp_path):
    demandes, prevues, *_ = service
    fichier, lot = tmp_path / "r.csv", [annonce(1), annonce(2), annonce(3)]
    prevues += ["logiciel", 400]
    with pytest.raises(urllib.error.HTTPError):
        en_ligne.ranger_le_lot(lot, fichier)
    faites = en_ligne.ranger_le_lot(lot, fichier)
    assert [faites[a["idweb"]]["categorie"] for a in lot] == ["logiciel", "conseil", "conseil"]
    assert len(demandes) == 4  # la première annonce n'est pas redemandée


@pytest.mark.parametrize("changees, reussi", [(5, True), (6, False)])
def test_regle_de_verification(changees, reussi):
    """Sur 100 annonces, 5 réponses différentes sont acceptées, pas 6."""
    colab = {f"26-{i}": {"categorie": "conseil"} for i in range(100)}
    recues = {i: {"categorie": "logiciel" if k < changees else "conseil", "secondes": "1", "morceaux_lus": "2700"}
              for k, i in enumerate(colab)}
    bilan = en_ligne.comparer_les_reponses(recues, colab, colab)
    assert bilan["memes_reponses_que_sur_colab"] == 100 - changees and bilan["reussi"] is reussi
