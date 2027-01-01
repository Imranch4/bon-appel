"""Vérifie que les règles fixées sont cohérentes entre elles et avec la page."""
import csv
import json
from collections import Counter
from pathlib import Path

import pytest

from mesurer_besoin import DESCRIPTEURS_INFORMATIQUES
from regles import REGLES, juger

RACINE = Path(__file__).resolve().parent.parent
PAGE = (RACINE / "docs" / "03_cahier_des_charges.md").read_text(encoding="utf-8")


def test_periodes_sans_chevauchement():
    p = REGLES["periodes"]
    assert p["entrainement"][0] < p["entrainement"][1] <= p["petit_lot"][0]
    assert p["petit_lot"][0] < p["petit_lot"][1] <= p["test"][0] < p["test"][1]


def test_tailles_des_lots():
    assert sum(REGLES["tirage"]["test"].values()) == 300
    assert sum(REGLES["tirage"]["petit_lot"].values()) == 150
    assert sum(REGLES["tirage"]["entrainement"].values()) == 2500
    for origine, n in REGLES["tirage"]["test"].items():
        assert f"| {n} | {REGLES['tirage']['petit_lot'][origine]} |" in PAGE


def test_meme_liste_de_descripteurs():
    assert set(REGLES["entree"]["descripteurs"]) == DESCRIPTEURS_INFORMATIQUES


@pytest.mark.parametrize(
    "bas, haut, verdict",
    [(0.01, 0.12, "A est meilleure"), (-0.12, -0.01, "A est moins bonne"),
     (-0.05, 0.05, "A est à peu près aussi bonne"), (-0.15, 0.02, "pas de conclusion"),
     (0.0, 0.08, "A est à peu près aussi bonne"), (-0.10, 0.02, "pas de conclusion")],
)
def test_juger(bas, haut, verdict):
    assert juger(bas, haut) == verdict


def test_juger_refuse_un_intervalle_inverse():
    with pytest.raises(ValueError):
        juger(0.2, 0.1)


def test_page_conforme_aux_mesures():
    r = json.loads((RACINE / "docs" / "resultats" / "03_cadrage.json").read_text(encoding="utf-8"))
    assert f"{r['nouveaux_marches_avec_mot_cle_pendant_le_test']} marchés avec un mot-clé" in PAGE
    assert sum(r["composition_supposee"].values()) == 300
    ecarts = [p["marge_ecart_deux_modeles"] for p in r["precision_attendue"]]
    rappels = [p["marge_rappel_data_ia"] for p in r["precision_attendue"]]
    assert f"de {min(ecarts):.2f} à {max(ecarts):.2f}".replace(".", ",") in PAGE
    assert f"de {min(rappels) * 100:.0f} à {max(rappels) * 100:.0f} points" in PAGE
    # La marge choisie doit rester plus large que le hasard, sinon on ne pourrait jamais conclure.
    assert REGLES["jugement"]["marge_aussi_bien"] > max(ecarts)

    with open(RACINE / "docs" / "resultats" / "03_essai_tirage.csv", encoding="utf-8") as f:
        oui = Counter(l["theme"] for l in csv.DictReader(f) if l["parle_du_theme"] == "oui")
    assert f"{oui['data_ia']} parlent clairement de data ou d'IA, et {oui['cybersecurite']} de cybersécurité" in PAGE
