"""Vérifie la préparation de la liste du matin, sur des annonces inventées, sans appeler l'API."""
import gzip
import json
from datetime import date, datetime
from pathlib import Path

import pytest

from boamp import decompresser
from journee import heure_de_paris, passe_l_entree, premier_jour, preparer
from mesurer_journee import part_en_ligne

RACINE = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("descripteurs, cpv, attendu", [
    (["Logiciel", "Voirie"], None, True),       # mot-clé officiel, sans code
    (None, "72000000", True),                   # code « services informatiques »
    (["Voirie"], "48000000", True),             # code « logiciels », mauvais mot-clé
    (["Voirie"], "45233140", False),
    (None, None, False),
    (None, "34720000", False),                  # 72 au milieu du code ne compte pas
])
def test_entree(descripteurs, cpv, attendu):
    assert passe_l_entree(descripteurs, cpv) is attendu


@pytest.mark.parametrize("matin, attendu", [
    (date(2026, 12, 30), date(2026, 12, 29)),   # mercredi : depuis mardi
    (date(2026, 12, 28), date(2026, 12, 25)),   # lundi : depuis vendredi
    (date(2026, 12, 27), date(2026, 12, 25)),   # dimanche : depuis vendredi
])
def test_premier_jour(matin, attendu):
    assert premier_jour(matin) == attendu


def test_heure_de_paris():
    assert heure_de_paris("2026-07-28T10:00:00+00:00") == "2026-07-28T12:00+02:00"  # été
    assert heure_de_paris("2026-12-28T11:00:00+00:00") == "2026-12-28T12:00+01:00"  # hiver
    assert heure_de_paris(None) is None


def test_aucun_contact_dans_la_liste():
    donnees = {"MAPA": {
        "organisme": {"correspondantPRM": {"nom": "Durand", "mel": "a.durand@exemple.fr"}},
        "initial": {"description": {"objet": "Refonte du site. Questions : a.durand@exemple.fr ou 01 23 45 67 89"}}}}
    a = preparer({"idweb": "26-1", "objet": "Refonte du site", "nomacheteur": "Ville inventée",
                  "dateparution": "2026-12-30", "datelimitereponse": None, "descripteur_libelle": ["Site internet"],
                  "annonce_lie": None, "url_avis": "https://exemple.fr", "donnees": json.dumps(donnees)})
    texte = json.dumps(a, ensure_ascii=False)
    assert "Durand" not in texte and "@" not in texte and "01 23" not in texte
    assert "Refonte du site" in a["description"]
    assert a["gardee"] and a["remplace"] == []


def test_reponse_compressee_ou_non():
    texte = '{"total_count": 3, "nom": "marché"}'
    assert decompresser(gzip.compress(texte.encode())) == texte
    assert decompresser(texte.encode()) == texte


def test_part_en_ligne():
    jour = date(2026, 12, 8)
    arrivees = {jour: [datetime(2026, 12, 8, 3), datetime(2026, 12, 8, 7, 59), datetime(2026, 12, 8, 8),
                       datetime(2026, 12, 9, 1)]}
    assert part_en_ligne(arrivees, 8) == 50
    assert part_en_ligne(arrivees, 9) == 75


def test_page_conforme_aux_mesures():
    page = (RACINE / "docs" / "04_architecture.md").read_text(encoding="utf-8")
    r = json.loads((RACINE / "docs" / "resultats" / "04_journee.json").read_text(encoding="utf-8"))
    en_ligne = r["arrivee"]["pourcentage_en_ligne"]
    mediane, maximum = (str(r[f"secondes_{x}"]).replace(".", ",") for x in ("mediane", "maximum"))
    for phrase in (
        f"{r['gardes_mediane']} en général, {r['gardes_maximum']} au maximum sur {len(r['matins_essayes'])} matins",
        f"{mediane} secondes en général, {maximum} au maximum",
        f"**{en_ligne['8 h']} %** ({en_ligne['12 h']} % à 12 h, {en_ligne['18 h']} % à 18 h)",
        f"{r['arrivee']['avis']:,} avis parus sur {r['arrivee']['jours_de_semaine']} jours".replace(",", " "),
    ):
        assert phrase in page, phrase
    # Part gratuite d'Azure, avec un demi-processeur et 1 Go de mémoire.
    assert 180_000 / 0.5 / 3600 == 360_000 / 1 / 3600 == 100
