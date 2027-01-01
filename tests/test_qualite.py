"""Vérifie le contrôle qui bloque une modification et le suivi de chaque semaine. Annonces inventées, aucun appel au BOAMP."""
import json
from collections import Counter
from datetime import date

import numpy as np
import pytest

from controle_qualite import juger, lire_lot_publie, mesurer
from notes import CODES
from regles import CATEGORIES, RACINE, REGLES
from suivi_semaine import PARTS, comparer, compter, rapport

LIMITES = REGLES["controle"]
RESULTATS = RACINE / "docs" / "resultats"
REFERENCE = json.loads((RESULTATS / "12_suivi.json").read_text(encoding="utf-8"))["reference"]


def reponses(*choix: tuple[str, float]) -> np.ndarray:
    """Probabilités inventées : la catégorie choisie a la confiance donnée, les autres se partagent le reste."""
    p = np.array([np.full(len(CODES), (1 - x) / (len(CODES) - 1)) for _, x in choix])
    for ligne, (c, x) in zip(p, choix):
        ligne[CODES.index(c)] = x
    return p


# ---------- Le contrôle ----------
def test_un_marche_perdu_est_cache_sans_etre_a_verifier():
    vrai = np.array([CODES.index(c) for c in ("logiciel", "logiciel", "logiciel", "hors_sujet")])
    p = reponses(("hors_sujet", 0.9), ("hors_sujet", 0.5), ("logiciel", 0.9), ("hors_sujet", 0.9))
    assert mesurer(vrai, p, np.ones(4, dtype=bool))["marches_perdus"] == 1  # le deuxième est montré « à vérifier »
    assert mesurer(vrai, p, np.array([False, True, True, True]))["marches_perdus"] == 0  # hors de l'entrée : pas dans l'application


@pytest.mark.parametrize("changement, mot", [
    ({}, None), ({"f1_moyen": LIMITES["f1_minimum"] - 0.001}, "F1"),
    ({"marches_perdus": LIMITES["marches_perdus_maximum"] + 1}, "disparaissent"), ({"passent_l_entree": 0}, "entrée")])
def test_chaque_limite_bloque(changement, mot):
    juste_assez = {"f1_moyen": LIMITES["f1_minimum"], "marches_perdus": LIMITES["marches_perdus_maximum"],
                   "passent_l_entree": LIMITES["passent_l_entree"]}
    raisons = juger(juste_assez | changement, LIMITES)
    assert len(raisons) == (mot is not None) and all(mot in r for r in raisons)


def test_les_limites_sont_celles_mesurees():
    mesures = json.loads((RESULTATS / "12_controle.json").read_text(encoding="utf-8"))
    assert mesures["limites"] == {c: LIMITES[c] for c in mesures["limites"]}
    assert juger(mesures["actuel"], LIMITES) == []
    lot = lire_lot_publie()
    assert len(lot) == 150 and set(lot.values()) == set(CATEGORIES)


# ---------- Le suivi ----------
def semaine(avis: int = 2000, **changements) -> Counter:
    """Une semaine où chaque part est égale à sa référence."""
    c = Counter(avis=avis, gardees=round(avis * REFERENCE["entree"]), notees=round(avis * REFERENCE["entree"]))
    for nom, (haut, bas) in PARTS.items():
        if nom != "entree":
            c[haut] = round(c[bas] * REFERENCE[nom])
    return Counter({**c, **changements})


def en_alerte(semaines) -> set[str]:
    return {l["nom"] for l in comparer(semaines, REFERENCE) if l["alerte"]}


def test_une_periode_habituelle_ne_donne_pas_d_alerte():
    assert en_alerte([semaine()] * 4) == set()


def test_un_changement_net_donne_une_alerte():
    assert en_alerte([semaine(data_ia=10)] * 4) == {"data_ia"}
    assert en_alerte([semaine(sans_description=80)] * 4) == {"sans_description"}


def test_une_semaine_ne_suffit_pas_a_donner_l_alerte():
    assert en_alerte([semaine()] * 3 + [semaine(data_ia=10)]) == set()


def test_aucune_annonce_donne_une_alerte():
    vides = [Counter()] * 4
    assert en_alerte(vides) == set(PARTS)
    assert "Trop peu d'avis" in rapport(date(2026, 11, 30), vides, comparer(vides, REFERENCE))


def test_compter_une_semaine():
    class FauxTrieur:
        def ranger(self, annonces):
            return [("logiciel", 0.9), ("data_ia", 0.3)][:len(annonces)]
    base = {"objet": "Refonte", "description": "Un site", "cpv": "72000000", "gardee": True}
    c = compter([base, base | {"description": " ", "cpv": None}, base | {"gardee": False}], FauxTrieur())
    assert c == Counter(avis=3, gardees=2, notees=2, confiance_basse=1, sans_description=1, sans_cpv=1, logiciel=1, data_ia=1)


def test_le_rapport_nomme_l_alerte():
    semaines = [semaine(data_ia=10)] * 4
    texte = rapport(date(2026, 11, 30), semaines, comparer(semaines, REFERENCE))
    assert "**Alerte : Data et IA.**" in texte and "du 30/11/2026 au 27/12/2026" in texte
    assert "Rien d'inhabituel" in rapport(date(2026, 11, 30), [semaine()] * 4, comparer([semaine()] * 4, REFERENCE))
