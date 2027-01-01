"""Vérifie le fine-tuning : choix du modèle, parties, paquet pour Colab, résultats reçus et page publiée."""
import ast
import io
import json
import re
import zipfile
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
import pytest

import emballer_colab
import entrainer
import ranger_petit_modele
from annotation import CATEGORIES
from entrainer_tfidf import parties
from regles import REGLES

RACINE = Path(__file__).resolve().parent.parent
PETIT = REGLES["petit_modele"]
RESULTATS = RACINE / "docs" / "resultats"
PAGE = (RACINE / "docs" / "08_fine_tuning.md").read_text(encoding="utf-8")
annonce = lambda i: {"idweb": f"24-{i}", "objet": f"Titre {i}", "description": "Texte", "double": False}


def test_le_plus_leger_gagne_s_il_est_presque_aussi_bon():
    noms = ["léger", "moyen", "lourd"]
    notes = {("léger", 1): 0.70, ("léger", 2): 0.79, ("moyen", 1): 0.78, ("moyen", 2): 0.60,
             ("lourd", 1): 0.80, ("lourd", 2): 0.75}
    assert entrainer.choisir(notes, noms, 0.02) == ("léger", 2)
    assert entrainer.choisir(notes | {("léger", 2): 0.77}, noms, 0.02) == ("moyen", 1)
    assert entrainer.choisir(notes | {("lourd", 2): 0.90}, noms, 0.02) == ("lourd", 2)


def test_versions_des_candidats_fixees():
    assert len(PETIT["candidats"]) == 3
    assert all(re.fullmatch(r"[0-9a-f]{40}", c["version"]) for c in PETIT["candidats"])


def test_chaque_annonce_cachee_une_fois_et_categories_reparties():
    vrai = np.repeat(np.arange(6), [30, 60, 90, 30, 30, 60])
    numero = parties(vrai)
    assert sorted(set(numero)) == list(range(PETIT["parties"])) and (numero == parties(vrai)).all()
    for categorie in range(6):
        effectifs = np.bincount(numero[vrai == categorie])
        assert effectifs.max() - effectifs.min() <= 1


def test_lots_complets_et_de_longueurs_voisines():
    longueurs = np.random.default_rng(1).integers(10, 512, 400)
    lots = entrainer.former_lots(longueurs, 16, np.random.default_rng(0))
    assert sorted(np.concatenate(lots)) == list(range(400))
    assert np.mean([np.ptp(longueurs[l]) for l in lots]) < 60


def test_le_paquet_ne_contient_ni_test_ni_etiquettes_du_petit_lot(monkeypatch):
    lots = {"petit_lot": [annonce(1)], "entrainement": [annonce(i) for i in range(10, 28)], "test": [annonce(4)]}
    codes = list(CATEGORIES)
    reponses = {a["idweb"]: {"categorie": codes[i % 6]} for i, a in enumerate(lots["entrainement"])}
    monkeypatch.setattr(emballer_colab, "lire_lot", lambda lot: lots[lot])
    monkeypatch.setattr(emballer_colab, "lire_reponses", lambda lot, qui: {"entrainement": reponses}[lot])
    fichiers = emballer_colab.fine_tuning()
    lignes = lambda nom: [json.loads(l) for l in fichiers[f"colab/{nom}.jsonl"].splitlines()]
    assert set(lignes("petit_lot")[0]) == {"idweb", "objet", "description"}
    assert [l["categorie"] for l in lignes("entrainement")] == [r["categorie"] for r in reponses.values()]
    assert {l["partie"] for l in lignes("entrainement")} == {0, 1, 2}
    assert '"24-4"' not in "".join(fichiers.values())
    lots["petit_lot"].append(annonce(4))
    with pytest.raises(SystemExit, match="test"):
        emballer_colab.fine_tuning()


def test_programmes_colab_presents_dans_le_paquet():
    """Sur Colab, seuls trois programmes du dépôt sont disponibles : ils ne doivent pas en utiliser d'autres."""
    du_depot = {f.stem for f in (RACINE / "src").glob("*.py")}
    for nom in ("entrainer.py", "petit_modele.py", "suivi.py"):
        arbre = ast.parse((RACINE / "src" / nom).read_text(encoding="utf-8"))
        utilises = {n.name.split(".")[0] for x in ast.walk(arbre) if isinstance(x, ast.Import) for n in x.names}
        utilises |= {x.module.split(".")[0] for x in ast.walk(arbre) if isinstance(x, ast.ImportFrom)}
        assert utilises & du_depot <= {"petit_modele", "suivi"}


def archive_d_essais(ids, probabilites) -> zipfile.ZipFile:
    archive = zipfile.ZipFile(io.BytesIO(), "w")
    for c in PETIT["candidats"]:
        for vitesse in PETIT["vitesses"]:
            contenu = io.BytesIO()
            np.savez(contenu, idweb=ids, probabilites=probabilites)
            archive.writestr(f"essais/{c['nom']}_{vitesse}.npz", contenu.getvalue())
    return archive


def test_essais_recus_controles():
    ids, justes = ["24-1", "24-2"], np.full((2, 6), 1 / 6)
    assert len(ranger_petit_modele.lire_essais(archive_d_essais(ids, justes), ids)) == 6
    with pytest.raises(ValueError, match="annonces"):
        ranger_petit_modele.lire_essais(archive_d_essais(["24-1", "24-3"], justes), ids)
    with pytest.raises(ValueError, match="probabilités"):
        ranger_petit_modele.lire_essais(archive_d_essais(ids, justes * 2), ids)
    with pytest.raises(KeyError):
        ranger_petit_modele.lire_essais(zipfile.ZipFile(io.BytesIO(), "w"), ids)


def v(x: float, decimales: str = "0.01") -> str:
    return str(Decimal(str(x)).quantize(Decimal(decimales), ROUND_HALF_UP)).replace(".", ",")


def test_page_conforme_aux_resultats_de_tfidf():
    page, r = PAGE, json.loads((RESULTATS / "08_tfidf.json").read_text(encoding="utf-8"))
    croisee, regle, controle = r["validation_croisee"], r["regle_par_mots_cles"], r["petit_lot"]
    for code, nom in CATEGORIES.items():
        notes = " | ".join(v(x["f1_par_categorie"][code]) for x in (croisee, regle, controle))
        assert f"| {nom} | {notes} |" in page
    bas, haut = map(v, controle["fourchette_f1"])
    moyennes = " | ".join(f"**{v(x['f1_moyen'])}**" for x in (croisee, regle, controle))
    assert f"| {moyennes} (entre {bas} et {haut})" in page
    assert f"trouve {controle['rappel_data_ia'] * 100:.0f} % des marchés" in page
    assert f"{len(r['essais'])} réglages essayés" in page and r["reglage_retenu"].replace("0.1", "0,1") in page
    assert max(r["essais"], key=r["essais"].get) == r["reglage_retenu"]


def test_page_conforme_aux_resultats_du_petit_modele():
    r = json.loads((RESULTATS / "08_petit_modele.json").read_text(encoding="utf-8"))
    tfidf = json.loads((RESULTATS / "08_tfidf.json").read_text(encoding="utf-8"))["validation_croisee"]
    croisee, controle, final = r["validation_croisee"], r["petit_lot"], r["final"]
    # Le modèle retenu est bien celui que la règle désigne.
    notes = {(c["nom"], x): r["essais"][f"{c['nom']}, vitesse {x}"]["f1_moyen"]
             for c in PETIT["candidats"] for x in PETIT["vitesses"]}
    retenu = entrainer.choisir(notes, [c["nom"] for c in PETIT["candidats"]], PETIT["perte_acceptee"])
    assert retenu == (final["modele"], final["vitesse"]) and croisee["f1_moyen"] == notes[retenu]
    sans_gras = PAGE.replace("**", "")
    for (nom, vitesse), f1 in notes.items():
        minutes = v(r["essais"][f"{nom}, vitesse {vitesse}"]["minutes"], "0.1")
        assert f"| {nom} | {v(vitesse, '0.00001')} | {v(f1, '0.001')} | {minutes} min |" in sans_gras
    assert f"est à {v(max(notes.values()) - notes[retenu], '0.001')} derrière" in PAGE
    for code, nom in CATEGORIES.items():
        assert f"| {nom} | {' | '.join(v(x['f1_par_categorie'][code]) for x in (croisee, tfidf, controle))} |" in PAGE
    bas, haut = map(v, controle["fourchette_f1"])
    moyennes = " | ".join(v(x["f1_moyen"]) for x in (croisee, tfidf, controle))
    assert f"| Moyenne | {moyennes} (entre {bas} et {haut}) |" in sans_gras
    signe = lambda x: ("+" if x > 0 else "−") + v(abs(x), "0.001")
    for x in (croisee["contre_tfidf"], controle["contre_tfidf"], controle["contre_grand_modele"]):
        assert f"| {signe(x['ecart'])} | de {signe(x['fourchette'][0])} à {signe(x['fourchette'][1])} |" in PAGE
    assert [x["verdict"] for x in (croisee["contre_tfidf"], controle["contre_tfidf"], controle["contre_grand_modele"])] == [
        "A est meilleure", "A est à peu près aussi bonne", "pas de conclusion"]
    assert f"trouve {controle['rappel_data_ia']:.0%}".replace("%", " %") in PAGE
    assert f"{controle['precision_de_la_liste']:.0%} des annonces de sa liste".replace("%", " %") in PAGE
    temps = r["sur_le_pc"]["secondes_par_annonce_avec_un_coeur"]
    for mesure, texte in (("mediane", "Temps habituel pour une annonce"),
                          ("95_sur_100_sous", "Temps dépassé par 5 annonces sur 100")):
        for coeur, nom in (("coeur_rapide", "rapide"), ("coeur_lent", "lent")):
            petit, tfidf = v(temps["petit_modele"][coeur][mesure]), v(temps["tfidf"][coeur][mesure], "0.001")
            assert f"| {texte}, sur un cœur {nom} | {petit} s | {tfidf} s |" in PAGE
    # La version compressée n'est refusée que si elle change trop de réponses.
    accord, tailles = final["reponses_identiques"]["compresse"], final["megaoctets"]
    assert final["version_gardee"] == "entier" and accord < PETIT["accord_minimum_compresse"]
    assert f"Elle pèse {tailles['compresse']} Mo" in PAGE and f"pour {accord:.0%} des annonces seulement".replace("%", " %") in PAGE
    assert f"| {tailles['entier']} Mo |" in PAGE and f"en {final['secondes_d_apprentissage']} secondes" in PAGE
    assert r["sur_le_pc"]["reponses_identiques_a_colab"] == 1
