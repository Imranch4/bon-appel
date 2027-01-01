"""Vérifie la préparation des annonces d'entraînement et le programme qui interroge le grand modèle."""
import ast
import csv
import io
import json
import re
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

import emballer_colab
import etiqueter
import ranger_etiquettes
from annotation import CATEGORIES
from regles import REGLES
from tirer_lot import sans_copies

RACINE = Path(__file__).resolve().parent.parent
annonce = lambda i, objet="Titre": {"idweb": f"24-{i}", "objet": objet, "description": "Texte", "double": False}


def test_textes_identiques_retires():
    lot = [annonce(1, "Site internet"), annonce(2, "SITE INTERNET !"), annonce(3, "Réseau"), annonce(4, "Pare-feu")]
    assert [a["idweb"] for a in sans_copies(lot, [annonce(9, "réseau")])] == ["24-1", "24-4"]


def test_consigne_complete_et_sans_lien():
    texte = emballer_colab.consigne()
    assert all(f"`{c}`" in texte for c in CATEGORIES)
    assert "\n20. " in texte and "http" not in texte and "](" not in texte


@pytest.fixture
def lots(monkeypatch):
    contenu = {"petit_lot": [annonce(1)], "entrainement": [annonce(2), annonce(3)], "test": [annonce(4)]}
    monkeypatch.setattr(emballer_colab, "lire_lot", lambda lot: contenu[lot])
    monkeypatch.setattr(emballer_colab, "lire_reponses", lambda lot, qui: {"24-1": {"categorie": "conseil"}})
    return contenu


def test_le_paquet_ne_contient_jamais_le_test(lots):
    fichiers = emballer_colab.etiquetage()
    assert "24-4" not in "".join(fichiers.values()) and "24-3" in fichiers["colab/entrainement.jsonl"]
    assert json.loads(fichiers["colab/reglages.json"])["petit_lot"] == {"24-1": "conseil"}
    lots["entrainement"].append(annonce(4))
    with pytest.raises(SystemExit, match="test"):
        emballer_colab.etiquetage()


@pytest.fixture
def faux_modele(tmp_path, monkeypatch, lots):
    """Un faux grand modèle, qui répond selon le titre, et un dossier comme sur Colab."""
    for nom, texte in emballer_colab.etiquetage().items():
        if nom.startswith("colab/"):
            (tmp_path / Path(nom).name).write_text(texte, encoding="utf-8")
    modele = SimpleNamespace(demandes=[], reponse="conseil", lus=3000)

    def repondre(demande, timeout):
        modele.demandes.append(json.loads(demande.data))
        reponse = {"response": json.dumps({"categorie": modele.reponse}), "prompt_eval_count": modele.lus}
        return io.BytesIO(json.dumps(reponse).encode())

    monkeypatch.setattr(etiqueter, "DONNEES", tmp_path)
    monkeypatch.setattr(etiqueter.urllib.request, "urlopen", repondre)
    return modele


def lancer(monkeypatch, action: str, sortie: Path) -> None:
    monkeypatch.setattr("sys.argv", ["etiqueter.py", action, "--sortie", str(sortie)])
    etiqueter.main()


def test_essai_reussi_puis_entrainement_et_reprise(faux_modele, tmp_path, monkeypatch):
    sortie = tmp_path / "resultats"
    lancer(monkeypatch, "essai", sortie)
    assert json.loads((sortie / "essai.json").read_text(encoding="utf-8"))["accord"] == 1
    lancer(monkeypatch, "entrainement", sortie)
    assert len(faux_modele.demandes) == 3
    assert faux_modele.demandes[0]["format"]["properties"]["categorie"]["enum"] == list(CATEGORIES)
    # Coupure au milieu d'une ligne : seule l'annonce incomplète est refaite.
    fichier = sortie / "entrainement_grand_modele.csv"
    fichier.write_text("".join(fichier.read_text(encoding="utf-8").splitlines(True)[:2]) + "24-3,con", encoding="utf-8")
    lancer(monkeypatch, "entrainement", sortie)
    assert len(faux_modele.demandes) == 4
    with open(fichier, encoding="utf-8", newline="") as f:
        assert [l["idweb"] for l in csv.DictReader(f)] == ["24-2", "24-3"]


def test_essai_rate_bloque_la_suite(faux_modele, tmp_path, monkeypatch):
    faux_modele.reponse = "logiciel"
    lancer(monkeypatch, "essai", tmp_path / "r")
    lancer(monkeypatch, "entrainement", tmp_path / "r")
    lancer(monkeypatch, "test", tmp_path / "r")
    assert len(faux_modele.demandes) == 1 and not (tmp_path / "r" / "entrainement_grand_modele.csv").exists()


def test_paquet_d_evaluation_sans_etiquette_du_test(lots, monkeypatch):
    lues = []
    reponses = lambda lot, qui: lues.append(lot) or {"24-1": {"categorie": "conseil"}}
    monkeypatch.setattr(emballer_colab, "lire_reponses", reponses)
    monkeypatch.setattr("evaluer.verifier", lambda: None)
    fichiers = emballer_colab.evaluation()
    assert json.loads(fichiers["colab/test.jsonl"]) == {"idweb": "24-4", "objet": "Titre", "description": "Texte"}
    assert lues == ["petit_lot"] and "colab/entrainement.jsonl" not in fichiers

    def refuser():
        raise SystemExit("ont changé")

    monkeypatch.setattr("evaluer.verifier", refuser)
    with pytest.raises(SystemExit, match="changé"):
        emballer_colab.evaluation()


def test_annonce_trop_longue_refusee(faux_modele, tmp_path, monkeypatch):
    faux_modele.lus = etiqueter.CONTEXTE
    with pytest.raises(RuntimeError, match="trop longue"):
        lancer(monkeypatch, "essai", tmp_path / "r")


def test_programme_colab_sans_bibliotheque():
    arbre = ast.parse((RACINE / "src" / "etiqueter.py").read_text(encoding="utf-8"))
    modules = {n.name.split(".")[0] for x in ast.walk(arbre) if isinstance(x, ast.Import) for n in x.names}
    modules |= {x.module.split(".")[0] for x in ast.walk(arbre) if isinstance(x, ast.ImportFrom)}
    assert modules <= {"argparse", "csv", "json", "os", "sys", "time", "urllib", "pathlib"}


@pytest.mark.parametrize("nom", ["etiquetage_grand_modele", "fine_tuning", "evaluation_grand_modele"])
def test_notebook_valide(nom):
    notebook = json.loads((RACINE / "notebooks" / f"{nom}.ipynb").read_text(encoding="utf-8"))
    assert all(not c["outputs"] for c in notebook["cells"] if c["cell_type"] == "code")
    for code in ("".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"):
        ast.parse(re.sub(r"(?m)^!.*$", "pass", code))  # les lignes « ! » sont des commandes, pas du Python


def test_nombre_d_annonces_du_notebook():
    notebook = json.loads((RACINE / "notebooks" / "etiquetage_grand_modele.ipynb").read_text(encoding="utf-8"))
    total = sum(REGLES["tirage"]["entrainement"].values()) + sum(REGLES["tirage"]["petit_lot"].values())
    assert f"{total:,}".replace(",", " ") + " annonces" in "".join("".join(c["source"]) for c in notebook["cells"])


def test_correction_limitee_au_conseil_hors_entree():
    assert ranger_etiquettes.corriger("conseil", "hors_entree") == "hors_sujet"
    assert ranger_etiquettes.corriger("conseil", "proches_data_ia") == "conseil"
    assert ranger_etiquettes.corriger("logiciel", "hors_entree") == "logiciel"


def test_resultats_incomplets_refuses():
    def archive(lignes: str) -> zipfile.ZipFile:
        z = zipfile.ZipFile(io.BytesIO(), "w")
        z.writestr("test_grand_modele.csv", "idweb,categorie,secondes,morceaux_lus\n" + lignes)
        return z

    assert set(ranger_etiquettes.lire(archive("a,conseil,1,9\nb,logiciel,1,9\n"), "test", {"a", "b"})) == {"a", "b"}
    with pytest.raises(ValueError, match="attendues"):
        ranger_etiquettes.lire(archive("a,conseil,1,9\n"), "test", {"a", "b"})
    with pytest.raises(ValueError, match="attendues"):
        ranger_etiquettes.lire(archive("a,conseil,1,9\na,conseil,1,9\nb,conseil,1,9\n"), "test", {"a", "b"})
    with pytest.raises(ValueError, match="inconnues"):
        ranger_etiquettes.lire(archive("a,autre,1,9\n"), "test", {"a"})


def test_page_conforme_aux_etiquettes():
    page = (RACINE / "docs" / "07_donnees_entrainement.md").read_text(encoding="utf-8")
    r = json.loads((RACINE / "docs" / "resultats" / "07_etiquettes.json").read_text(encoding="utf-8"))
    p, e = r["petit_lot"], r["entrainement"]
    virgule = lambda x: f"{x:.2f}".replace(".", ",")
    assert f"{p['meme_reponse']} annonces sur {p['annonces']}, soit {p['meme_reponse'] / p['annonces'] * 100:.0f} %" in page
    assert p["meme_reponse"] / p["annonces"] >= REGLES["accord"]["accord_minimum_du_grand_modele"]
    bas, haut = map(virgule, p["fourchette_kappa"])
    assert f"kappa de {virgule(p['kappa'])} (entre {bas} et {haut})" in page
    for code, origines in e["par_categorie_et_origine"].items():
        n = list(origines.values())
        assert f"| {CATEGORIES[code]} | {' | '.join(map(str, n))} | {sum(n)} |" in page
    assert sum(sum(o.values()) for o in e["par_categorie_et_origine"].values()) == e["annonces"] == 2500
    assert f"{e['corrigees']} étiquettes changées" in page
    assert f"{virgule(r['secondes_par_annonce'])} seconde par annonce" in page
