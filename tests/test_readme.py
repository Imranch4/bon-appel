"""Vérifie que les deux README disent les mêmes chiffres que les fichiers de résultats, et que les étiquettes publiées sont propres."""
import csv
import json
import re
from collections import Counter
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
RESULTATS = RACINE / "docs" / "resultats"
METHODES = ["regle_corrigee", "tfidf", "petit_modele", "grand_modele"]
VERSIONS = {"README.md": "## La réponse", "README.en.md": "## The answer"}


def lire(nom: str) -> dict:
    return json.loads((RESULTATS / nom).read_text(encoding="utf-8"))


def texte(nom: str) -> str:
    """Le README avec des nombres écrits de la même façon dans les deux langues : 0,71 et 0.71, 2 500 et 2,500."""
    t = (RACINE / nom).read_text(encoding="utf-8")
    t = re.sub(r"(\d)[,  ](\d{3})(?!\d)", r"\1\2", t) if nom == "README.en.md" else re.sub(r"(\d)[  ](\d{3})(?!\d)", r"\1\2", t)
    return re.sub(r"(\d),(\d)", r"\1.\2", t)


@pytest.mark.parametrize("nom", VERSIONS)
def test_tableau_des_notes(nom):
    test = lire("09_evaluation.json")["methodes"]
    lignes = [l for l in texte(nom).split(VERSIONS[nom])[1].splitlines() if l.startswith("|")][2:6]
    assert len(lignes) == 4
    for methode, ligne in zip(METHODES, lignes):
        note, data, manques, prix = [c.strip(" *") for c in ligne.strip("|").split("|")][1:]
        mesure = test[methode]
        assert float(note) == round(mesure["f1_moyen"], 2), methode
        assert int(data.split()[0]) == mesure["confusions"][0][0], methode
        # Un marché manqué : une annonce informatique rangée hors sujet (dernière colonne).
        assert int(manques) == sum(l[-1] for l in mesure["confusions"][:-1]), methode
        dollars = next(v for k, v in mesure["temps"]["dollars_pour_1000"].items() if k in ("coeur_rapide", "carte_graphique"))
        ecrit = float(re.search(r"[\d.]+", prix).group())
        assert dollars < ecrit == 0.0001 if dollars < 0.0001 else ecrit == round(dollars, 3), methode


@pytest.mark.parametrize("nom", VERSIONS)
def test_objectifs_et_page(nom):
    t, tfidf = texte(nom), lire("09_evaluation.json")["methodes"]["tfidf"]
    assert f"{100 * (1 - tfidf['rappel_data_ia']):.0f}" == "33" and re.search(r"33 ?% \| ❌", t)
    assert f"{100 * tfidf['precision_de_la_liste']:.0f}" == "88" and re.search(r"88 ?% \| ✅", t)
    assert tfidf["temps"]["coeur_rapide"]["mediane"] == 0.0013 and "| 0.0013 second" in t
    doute = lire("10_confiance.json")["test"]
    assert (doute["dont_montres_a_verifier"], doute["marches_caches_a_tort"]) == (5, 6)
    assert re.search(r"5 (des|of the) 6", t)


@pytest.mark.parametrize("nom", VERSIONS)
def test_petit_contre_grand(nom):
    test, t = lire("09_evaluation.json")["methodes"], texte(nom)
    petit, grand = test["petit_modele"]["temps"], test["grand_modele"]["temps"]
    prix = [grand["dollars_pour_1000"]["carte_graphique"] / petit["dollars_pour_1000"][c] for c in ("coeur_lent", "coeur_rapide")]
    temps = [grand["carte_graphique"]["moyenne"] / petit[c]["moyenne"] for c in ("coeur_lent", "coeur_rapide")]
    # Arrondi vers le bas : on ne promet jamais plus que la mesure.
    for bas, haut in (prix, temps):
        assert re.search(rf"\b{int(bas)} (à|to) {int(haut)} (fois|times)", t), (bas, haut)


def test_memes_nombres_dans_les_deux_langues():
    def nombres(nom):
        t = re.sub(r"```.*?```", "", texte(nom), flags=re.S)
        t = re.sub(r"\]\([^)]*\)", "]", t)  # sans les adresses
        return Counter(re.findall(r"\d+(?:\.\d+)?", t))
    francais, anglais = (nombres(n) for n in VERSIONS)
    assert francais == anglais, f"Seulement en français : {francais - anglais}. Seulement en anglais : {anglais - francais}."


def test_etiquettes_publiees():
    def numeros(chemin):
        with open(RACINE / chemin, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    lignes = numeros("docs/resultats/07_etiquettes_entrainement.csv")
    assert list(lignes[0]) == ["idweb", "categorie"], "seulement le numéro et la catégorie, jamais le texte"
    attendu = lire("07_etiquettes.json")["entrainement"]["par_categorie_et_origine"]
    assert Counter(l["categorie"] for l in lignes) == {c: sum(v.values()) for c, v in attendu.items()}
    entrainement = {l["idweb"] for l in lignes}
    assert len(entrainement) == 2500
    for autre, taille in (("config/petit_lot.csv", 150), ("docs/resultats/09_reponses.csv", 300)):
        autres = {l["idweb"] for l in numeros(autre)}
        assert len(autres) == taille and not autres & entrainement, autre
