"""Vérifie l'évaluation finale : calculs, protections du test, prix et page publiée."""
import csv
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
import pytest

import analyser_erreurs
import evaluer
from annotation import CATEGORIES
from notes import CODES, HORS_SUJET, en_nombres, f1_moyen
from regles import REGLES

RACINE = Path(__file__).resolve().parent.parent
PAGE = (RACINE / "docs" / "09_evaluation.md").read_text(encoding="utf-8")


def test_la_methode_simple_gagne_sauf_vraie_difference():
    assert evaluer.methode_designee("A est meilleure") == "petit_modele"
    for verdict in ("A est à peu près aussi bonne", "pas de conclusion", "A est moins bonne"):
        assert evaluer.methode_designee(verdict) == "tfidf"


@pytest.fixture
def resultat():
    """120 annonces inventées : une méthode parfaite, les autres répondent toujours « hors sujet »."""
    vrai = np.tile(np.arange(6), 20)
    rien = np.full(120, HORS_SUJET)
    reponses = {nom: rien for nom in evaluer.METHODES} | {"petit_modele": vrai}
    origines = np.where(vrai == HORS_SUJET, "hors_entree", "autres_de_l_entree")
    officiel = vrai < 2  # deux catégories informatiques sur cinq
    return evaluer.evaluer(vrai, reponses, origines, np.ones(120), officiel)


def test_calculs_sur_un_cas_connu(resultat):
    parfaite, rien = resultat["methodes"]["petit_modele"], resultat["methodes"]["tfidf"]
    assert parfaite["f1_moyen"] == parfaite["rappel_data_ia"] == 1 and parfaite["erreurs"] == 0
    assert all(parfaite["objectifs_atteints"].values()) and parfaite["liste_du_matin"] == {"precision": 1, "trouvees": 1}
    assert parfaite["confusions"] == (20 * np.eye(6, dtype=int)).tolist()
    assert rien["erreurs"] == 100 and rien["rappel_data_ia"] == 0 and rien["liste_du_matin"]["trouvees"] == 0
    assert not rien["objectifs_atteints"]["precision_de_la_liste"]  # une liste vide n'atteint aucun objectif
    assert resultat["filtre_officiel"] == {"precision": 1, "trouvees": 0.4}
    assert resultat["par_categorie"] == {c: 20 for c in CODES} and resultat["trop_rares_pour_juger"] == []
    assert [(e["a"], e["b"]) for e in resultat["ecarts"]] == [tuple(c) for c in REGLES["evaluation"]["comparaisons"]]
    assert resultat["methode_designee_par_la_regle"] == "petit_modele"


def test_cout_et_temps_du_grand_modele():
    assert evaluer.cout_pour_1000(1) == pytest.approx(0.03)  # 1 000 s x (1 processeur + 2 Go)
    assert evaluer.cout_pour_1000(1, carte=True) == pytest.approx(0.121)
    recues = [{"secondes": "300", "morceaux_lus": "2000"}, {"secondes": "2", "morceaux_lus": "4000"}]
    t = evaluer.temps_du_grand(recues)  # la première annonce attend le chargement du modèle
    assert t["carte_graphique"]["moyenne"] == 2 and t["morceaux_lus"] == 3000
    assert t["dollars_pour_1000"] == {"carte_graphique": 0.242, "api": 0.45}


def test_reponses_publiees_sans_texte(tmp_path):
    fichier = tmp_path / "r.csv"
    evaluer.ecrire_reponses(["26-1", "26-2"], np.array([0, 5]), {"tfidf": np.array([1, 5])}, fichier)
    with open(fichier, encoding="utf-8", newline="") as f:
        assert list(csv.reader(f)) == [["idweb", "etiquette", "tfidf"], ["26-1", "data_ia", "logiciel"],
                                       ["26-2", "hors_sujet", "hors_sujet"]]


def test_methodes_fixees():
    fixees = REGLES["evaluation"]["empreintes"]
    assert set(fixees) == set(evaluer.METHODES) - {"grand_modele"}
    bilan = json.loads((RACINE / "docs" / "resultats" / "08_petit_modele.json").read_text(encoding="utf-8"))
    assert fixees["petit_modele"] == bilan["final"]["empreinte"]


@pytest.fixture
def modeles(tmp_path, monkeypatch):
    """Deux faux modèles, et les vraies règles par mots-clés."""
    monkeypatch.setattr(evaluer, "MODELES", tmp_path)
    monkeypatch.setattr(evaluer, "DOSSIER", tmp_path)
    for nom in ("tfidf.joblib", "modele.onnx"):
        (tmp_path / nom).write_bytes(b"modele")
    return tmp_path


def test_regles_par_mots_cles_inchangees(modeles):
    codes = evaluer.empreintes_des_methodes()
    assert all(codes[r] == REGLES["evaluation"]["empreintes"][r] for r in evaluer.REGLES_PAR_MOTS)


def test_un_changement_bloque_l_evaluation(modeles, monkeypatch):
    with pytest.raises(SystemExit, match="tfidf.*petit_modele"):
        evaluer.verifier()
    monkeypatch.setitem(REGLES["evaluation"], "empreintes", evaluer.empreintes_des_methodes())
    monkeypatch.setattr(evaluer, "lire_lot", lambda lot: [{"idweb": "26-1"}])
    monkeypatch.setattr(evaluer, "lire_reponses", lambda lot, qui: {"26-1": {"categorie": "conseil"}})
    with pytest.raises(SystemExit, match="annonces de test"):
        evaluer.verifier()
    # Bonnes annonces, mais étiquettes changées.
    code, publie = evaluer.empreinte, json.loads((evaluer.RESULTATS / "05_tirage.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(evaluer, "empreinte", lambda x: publie["test"]["empreinte"] if x == ["26-1"] else code(x))
    with pytest.raises(SystemExit, match="étiquettes"):
        evaluer.verifier()


@pytest.mark.parametrize("action", [["verifier"], ["test", "resultats.zip"]])
def test_le_test_ne_sert_qu_une_fois(tmp_path, monkeypatch, action):
    (tmp_path / "bilan.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(evaluer, "BILAN", tmp_path / "bilan.json")
    monkeypatch.setattr("sys.argv", ["evaluer.py", *action])
    with pytest.raises(SystemExit, match="une fois"):
        evaluer.main()


def test_prix_de_la_page():
    prix = REGLES["prix"]
    for nom in ("processeur", "go_de_memoire", "carte_graphique"):
        assert f"| {prix[nom]:.6f} $ par seconde".replace(".", ",") in PAGE
    assert f"{prix['api_million_de_morceaux_lus']:.2f} $ par million".replace(".", ",") in PAGE
    assert f"{prix['processeurs_loues']} processeur et {prix['go_loues']} Go" in PAGE


# ---------- Les résultats publiés ----------
BILAN = json.loads((RACINE / "docs" / "resultats" / "09_evaluation.json").read_text(encoding="utf-8"))
VERIFICATIONS = json.loads((RACINE / "docs" / "resultats" / "09_verifications.json").read_text(encoding="utf-8"))
NOTES = BILAN["methodes"]


def fr(x: float, chiffres: int = 2, signe: str = "") -> str:
    """0.706 devient « 0,71 », comme dans la page. Le signe moins est celui de la typographie."""
    arrondi = Decimal(str(x)).quantize(Decimal(1).scaleb(-chiffres), ROUND_HALF_UP)
    return f"{arrondi:{signe}}".replace(".", ",").replace("-", "−")


def ligne(debut: str) -> str:
    """La ligne de tableau qui commence par ce texte, sans les mots en gras."""
    return next(l for l in PAGE.replace("**", "").splitlines() if l.startswith(f"| {debut} |"))


@pytest.mark.parametrize("nom", evaluer.METHODES)
def test_tableau_des_notes(nom):
    m = NOTES[nom]
    temps = m["temps"].get("coeur_rapide") or m["temps"]["carte_graphique"]
    attendu = (f"| {evaluer.METHODES[nom]} | {fr(m['f1_moyen'])} | {' à '.join(map(fr, m['fourchette_f1']))} | "
               f"{m['confusions'][0][0]} sur 15 | {m['erreurs']} | {fr(temps['mediane'], 4)} s")
    assert ligne(evaluer.METHODES[nom]).startswith(attendu)
    prix = m["temps"]["dollars_pour_1000"]
    prix = prix.get("coeur_rapide") or prix["carte_graphique"]
    assert ligne(evaluer.METHODES[nom]).endswith("moins de 0,0001 $ |" if prix < 0.0001 else f"| {fr(prix, 3)} $ |")


def test_les_reponses_publiees_redonnent_les_notes():
    resultats = analyser_erreurs.lire_resultats()
    assert len(resultats) == len({r["idweb"] for r in resultats}) == BILAN["annonces"] == 300
    vrai = en_nombres([r["etiquette"] for r in resultats])
    for nom, m in NOTES.items():
        reponses = en_nombres([r[nom] for r in resultats])
        assert round(f1_moyen(vrai, [reponses]), 3) == m["f1_moyen"]
        assert (np.array(m["confusions"]).sum(1) == np.bincount(vrai)).all()
        assert np.array(m["confusions"]).diagonal().sum() == 300 - m["erreurs"] == (vrai == reponses).sum()


def test_tableau_des_comparaisons():
    noms = {"petit_modele": "Petit modèle", "tfidf": "TF-IDF", "grand_modele": "Grand modèle", "regle_corrigee": "Règle corrigée"}
    verdicts = {"A est à peu près aussi bonne": "À peu près aussi bon", "A est moins bonne": "Moins bon"}
    for e in BILAN["ecarts"]:
        bornes = " à ".join(fr(x, 3) for x in e["fourchette"])
        assert (f"| {noms[e['a']]} | {noms[e['b']]} | {fr(e['ecart'], 3)} | {bornes} | {verdicts[e['verdict']]} |"
                in PAGE.replace("**", ""))
    assert BILAN["methode_designee_par_la_regle"] == "tfidf"
    # Mêmes verdicts quand on garde seulement les annonces où le jury est unanime.
    unanime = VERIFICATIONS["jury_unanime"]
    assert [e["verdict"] for e in unanime["ecarts"]] == [e["verdict"] for e in BILAN["ecarts"]] and unanime["annonces"] == 280


def test_objectifs_de_la_page():
    colonnes = ("regle_corrigee", "tfidf", "petit_modele", "grand_modele")
    lire = lambda debut, j: ligne(debut).split(" | ")[j + 1].rstrip(" |")
    for j, nom in enumerate(colonnes):
        m, atteint = NOTES[nom], lambda c: "Oui" if NOTES[nom]["objectifs_atteints"][c] else "Non"
        assert lire("F1 moyen de 0,70 ou plus", j) == f"{atteint('f1_moyen')} ({fr(m['f1_moyen'])})"
        assert lire("20 % ou moins de marchés « Data et IA » manqués", j) == (
            f"{atteint('rappel_data_ia')} ({fr(100 * (1 - m['rappel_data_ia']), 0)} %)")
        assert lire("Précision de la liste de 80 % ou plus", j) == (
            f"{atteint('precision_de_la_liste')} ({fr(100 * m['precision_de_la_liste'], 0)} %)")
        mieux = m["liste_du_matin"]["trouvees"] > BILAN["filtre_officiel"]["trouvees"]
        assert lire("Plus de marchés trouvés que le filtre officiel", j) == ("Oui" if mieux else "Non")
    petit, grand = NOTES["petit_modele"]["temps"], NOTES["grand_modele"]["temps"]
    fois = [int(grand["carte_graphique"]["moyenne"] / petit[c]["moyenne"]) for c in ("coeur_rapide", "coeur_lent")]
    assert f"cœur rapide ({fois[0]} fois), non sur un cœur lent ({fois[1]} fois)" in PAGE and fois[1] < 5 <= fois[0]
    fois = [int(grand["dollars_pour_1000"]["carte_graphique"] / petit["dollars_pour_1000"][c]) for c in ("coeur_rapide", "coeur_lent")]
    assert f"{fois[0]} fois sur un cœur rapide, {fois[1]} fois sur un cœur lent" in PAGE and min(fois) >= 5


def test_liste_du_matin_de_la_page():
    liste = VERIFICATIONS["liste_du_matin"]
    vraie = {"filtre_officiel": BILAN["filtre_officiel"]} | {n: m["liste_du_matin"] for n, m in NOTES.items()}
    for debut, nom in (("Filtre officiel du BOAMP", "filtre_officiel"), ("TF-IDF", "tfidf"), ("Règle corrigée", "regle_corrigee"),
                       ("Petit modèle", "petit_modele"), ("Grand modèle", "grand_modele")):
        part = lambda x: f"{100 * x:.0f} %"
        assert (f"| {debut} | {liste[nom]['marches_manques']} | {liste[nom]['annonces_inutiles']} | "
                f"{part(vraie[nom]['precision'])} | {part(vraie[nom]['trouvees'])} |") in PAGE


def test_categories_de_la_page():
    for k, (code, nom) in enumerate(CATEGORIES.items()):
        f1 = []
        for m in analyser_erreurs.MODELES_COMPARES:
            c = np.array(NOTES[m]["confusions"])
            f1.append(f"{2 * c[k, k] / (c[k].sum() + c[:, k].sum()):.2f}".replace(".", ","))
        assert ligne(nom) == f"| {nom} | {BILAN['par_categorie'][code]} | {' | '.join(f1)} |"


def test_resultat_du_readme():
    readme = (RACINE / "README.md").read_text(encoding="utf-8")
    for nom in ("regle_corrigee", "tfidf", "petit_modele", "grand_modele"):
        m = NOTES[nom]
        assert f"| {evaluer.METHODES[nom]} | {fr(m['f1_moyen'])} | {m['confusions'][0][0]} sur 15 |" in readme


def test_methode_retenue():
    """La décision, le tableau des causes et les chiffres cités viennent des fichiers de résultats."""
    assert (REGLES["application"]["methode"], REGLES["application"]["en_option"]) == ("tfidf", "grand_modele")
    assert REGLES["application"]["methode"] == BILAN["methode_designee_par_la_regle"]
    assert max(NOTES, key=lambda m: NOTES[m]["f1_moyen"]) == REGLES["application"]["en_option"]
    liste, erreurs = VERIFICATIONS["liste_du_matin"], json.loads(
        (RACINE / "docs" / "resultats" / "09_erreurs.json").read_text(encoding="utf-8"))
    tfidf, grand, officiel = liste["tfidf"], liste["grand_modele"], liste["filtre_officiel"]
    assert grand["marches_manques"] == 0 and f"et propose {grand['annonces_inutiles']} annonces inutiles" in PAGE
    assert f"TF-IDF manque {tfidf['marches_manques']} marchés et propose {tfidf['annonces_inutiles']} annonces inutiles" in PAGE
    assert f"que le filtre officiel, {tfidf['marches_manques']} contre {officiel['marches_manques']}" in PAGE
    assert (f"corriger {erreurs['corrigees_sans_un_mot']} des {erreurs['erreurs_de_tfidf_et_du_petit_modele']} erreurs") in PAGE
    causes = analyser_erreurs.CAUSES | {"etiquette_douteuse": "La réponse attendue semble fausse", "autre": "Autre"}
    assert all(f"| {causes[c]} | {n} |" in PAGE for c, n in erreurs["causes"].items())
