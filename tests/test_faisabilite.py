"""Vérifie l'extraction des textes et les groupes, sur des annonces inventées."""
import csv
import json
from pathlib import Path

import pytest

from contenu import extraire, masquer
from faisabilite import borne_haute, former_groupes, normaliser

RACINE = Path(__file__).resolve().parent.parent
CONTACT = "Alix Exemple"


def cpv(code: str) -> dict:
    return {"cbc:ItemClassificationCode": {"@listName": "cpv", "#text": code}}


def projet(nom: str, description: str, code: str) -> dict:
    return {"cbc:Name": {"@languageID": "FRA", "#text": nom}, "cbc:Description": {"#text": description},
            "cac:MainCommodityClassification": cpv(code)}


EFORMS = {"EFORMS": {"ContractNotice": {
    "cac:Contact": {"cbc:Name": CONTACT},
    "cac:ProcurementProject": projet("Entrepôt de données", "Créer un entrepôt", "72300000"),
    "cac:ProcurementProjectLot": [{"cac:ProcurementProject": projet("Lot 1", "Créer un entrepôt", "72300000")},
                                  {"cac:ProcurementProject": projet("Lot 2", "Former les agents", "80500000")}]}}}
FNS = {"FNSimple": {"organisme": {"nomContact": CONTACT}, "initial": {
    "natureMarche": {"intitule": "Site internet", "description": "Refaire le site",
                     "codeCPV": {"objetPrincipal": {"classPrincipale": "72413000"}}},
    "lots": {"lot": {"description": "Lot unique", "codeCPV": {"objetPrincipal": {"classPrincipale": "72400000"}}}}}}}
MAPA = {"MAPA": {"organisme": {"correspondantPRM": {"nom": CONTACT}}, "initial": {
    "description": {"objet": "Achat de logiciels"}, "caracteristiques": {"principales": "Trois logiciels"}}}}
DSP = {"DSP": {"organisme": {"PersonnePhysique": {"nom": CONTACT}}, "initial": {"descriptionMarche": {
    "titreMarche": "Réseau public", "description": "Exploiter le réseau",
    "CPV": {"objetPrincipal": {"classPrincipale": "64200000"}}}}}}
DIVERS = {"DIVERS": {"organisme": {"correspondantPRM": {"nom": CONTACT}}, "initial": {"description": {
    "objet": {"txtLibre": {"champsLibre": ["Appel à projets", "Numérique"]}},
    "descriptionMarche": {"CPV": {"objetPrincipal": {"classPrincipale": "72000000"}}}}}}}


@pytest.mark.parametrize(
    "annonce, description, principal, codes, lots",
    [(EFORMS, "Entrepôt de données\nCréer un entrepôt\nLot 1\nLot 2\nFormer les agents", "72300000",
      ["72300000", "80500000"], 2),
     (FNS, "Site internet\nRefaire le site\nLot unique", "72413000", ["72413000", "72400000"], 1),
     (MAPA, "Achat de logiciels\nTrois logiciels", None, [], 0),
     (DSP, "Réseau public\nExploiter le réseau", "64200000", ["64200000"], 0),
     (DIVERS, "Appel à projets\nNumérique", "72000000", ["72000000"], 0)],
    ids=["EFORMS", "FNSimple", "MAPA", "DSP", "DIVERS"],
)
def test_extraire(annonce, description, principal, codes, lots):
    r = extraire(json.dumps(annonce))
    assert r["description"] == description
    assert (r["cpv_principal"], r["cpv"], r["nb_lots"]) == (principal, codes, lots)
    assert CONTACT not in json.dumps(r, ensure_ascii=False), "un nom de contact a été gardé"


def test_masquer():
    texte = masquer("Écrire à achats@exemple.fr ou appeler le 01 23 45 67 89, marché 2026-0278")
    assert texte == "Écrire à [e-mail] ou appeler le [téléphone], marché 2026-0278"


def test_normaliser():
    assert normaliser("  Accès Internet – Écoles ! ") == "acces internet ecoles"
    # L'apostrophe courbe et l'apostrophe droite donnent le même résultat.
    assert normaliser("d’intelligence") == normaliser("d'intelligence") == "d intelligence"
    assert normaliser("Maîtrise d’œuvre") == "maitrise d oeuvre"
    assert normaliser(None) == ""


def test_groupes():
    def a(numero, titre, acheteur="Ville A", dossier=None, liens=None):
        return {"idweb": numero, "objet": titre, "nomacheteur": acheteur, "contractfolderid": dossier,
                "annonce_lie": liens}

    g = former_groupes([
        a("1", "Logiciel de paie"),
        a("2", "Logiciel de paie corrigé", liens=["1"]),  # correction de 1
        a("3", "LOGICIEL DE PAIE."),                      # même titre et même acheteur que 1
        a("4", "Logiciel de paie", acheteur="Ville B"),   # autre acheteur : autre marché
        a("5", "Serveurs", dossier="d1"),
        a("6", "Résultat", dossier="d1"),                 # même dossier que 5
        a("7", "Autre", liens=["99"]),                    # cite une annonce absente de l'échantillon
        a("8", "Encore un", liens=["99"]),                # cite la même : même groupe que 7
    ])
    assert g["1"] == g["2"] == g["3"] and g["5"] == g["6"] and g["7"] == g["8"]
    assert len({g["1"], g["4"], g["5"], g["7"]}) == 4


def test_borne_haute():
    # Zéro cas sur 200 : moins de 1,5 % environ (règle du « 3 sur n »).
    assert borne_haute(0, 200) == pytest.approx(3 / 200, rel=0.02)


def test_page_conforme_aux_mesures():
    page = (RACINE / "docs" / "02_faisabilite.md").read_text(encoding="utf-8")
    r = json.loads((RACINE / "docs" / "resultats" / "02_faisabilite.json").read_text(encoding="utf-8"))

    def nombre(n: int) -> str:
        return f"{n:,}".replace(",", " ")

    info = r["avis_informatiques"]
    assert (f"| **Sur 12 mois** | **{nombre(info['avis'])}** | "
            f"**{nombre(info['corrections_publiees_comme_avis'])}** | **{nombre(info['marches_distincts'])}** |") in page
    with open(RACINE / "docs" / "resultats" / "02_par_mois.csv", encoding="utf-8") as f:
        for m in csv.DictReader(f):
            assert f"| {m['avis_informatiques']} | {m['corrections']} | {m['marches_distincts']} |" in page
    for l in r["lecture_de_titres"].values():
        assert (f"| {nombre(l['annonces_distinctes'])} | {l['lus']} | {l['informatique_oui']} | "
                f"{l['informatique_doute']} | {l['data_ia_oui']} |") in page
    for n in (r["toutes_les_annonces"], r["tous_les_avis"]["corrections_publiees_comme_avis"],
              r["rectificatifs_a_part"], *r["avis_informatiques_par_an"].values(),
              r["lecture_de_titres"]["ni_l_un_ni_l_autre"]["maximum_informatique"]):
        assert nombre(n) in page
