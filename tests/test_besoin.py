"""Vérifie les calculs de la page « besoin » sur des annonces inventées."""
import json
from datetime import date
from pathlib import Path

from mesurer_besoin import delai_jours, est_informatique, jours_de_semaine, mois_entre, resumer

RACINE = Path(__file__).resolve().parent.parent


def annonce(parution: str, limite: str | None, *descripteurs: str) -> dict:
    return {"idweb": "x", "dateparution": parution, "datelimitereponse": limite,
            "descripteur_libelle": list(descripteurs) or None}


def test_mois_entre_passe_l_annee():
    mois = mois_entre(date(2025, 11, 1), date(2026, 2, 1))
    assert mois == [(date(2025, 11, 1), date(2025, 12, 1)), (date(2025, 12, 1), date(2026, 1, 1)),
                    (date(2026, 1, 1), date(2026, 2, 1))]


def test_delai():
    assert delai_jours(annonce("2026-03-02", "2026-04-01T10:00:00+00:00")) == 30
    assert delai_jours(annonce("2026-03-02", None)) is None


def test_descripteur_informatique():
    assert est_informatique(annonce("2026-03-02", None, "Maintenance", "Logiciel"))
    assert not est_informatique(annonce("2026-03-02", None, "Voirie"))
    assert not est_informatique(annonce("2026-03-02", None))


def test_jours_de_semaine_sans_week_end():
    # Du lundi 2 au dimanche 8 mars 2026
    assert len(jours_de_semaine(date(2026, 3, 2), date(2026, 3, 9))) == 5


def test_resumer():
    annonces = [
        annonce("2026-03-02", "2026-03-12T10:00:00+00:00"),  # 10 jours
        annonce("2026-03-02", "2026-04-01T10:00:00+00:00"),  # 30 jours
        annonce("2026-03-03", "2026-04-02T10:00:00+00:00"),  # 30 jours
        annonce("2026-03-03", "2026-03-01T10:00:00+00:00"),  # date limite déjà passée
        annonce("2026-03-04", None),                         # pas de date limite
    ]
    r = resumer(annonces, date(2026, 3, 2), date(2026, 3, 9))
    assert r["annonces"] == 5
    # 2, 2, 1, 0 et 0 annonces : les deux jours vides comptent.
    assert r["mediane_par_jour_de_semaine"] == 1
    assert r["sans_date_limite"] == 1 and r["date_limite_avant_publication"] == 1
    assert r["delai_median_jours"] == 30
    assert r["part_moins_de_15_jours"] == 0.333


def test_chiffres_de_la_page():
    """Les chiffres écrits dans la page viennent bien de la mesure."""
    page = (RACINE / "docs" / "01_besoin.md").read_text(encoding="utf-8").replace("\u202f", " ")
    mesure = json.loads((RACINE / "docs" / "resultats" / "01_besoin.json").read_text(encoding="utf-8"))
    for cle in ("tous_les_avis_de_marche", "descripteur_informatique_provisoire"):
        m = mesure[cle]
        for valeur in (m["annonces"], m["mediane_par_jour_de_semaine"], m["maximum_par_jour"],
                       m["delai_median_jours"]):
            assert f"| {valeur:,.0f} |".replace(",", " ") in page, f"{valeur} absent de la page"
