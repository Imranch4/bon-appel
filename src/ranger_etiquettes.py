"""Vérifie et range les étiquettes rapportées de Google Colab.

Usage : python src/ranger_etiquettes.py <chemin de resultats_grand_modele.zip>
Résultats : data/annotation/*_reponses_grand_modele.csv et docs/resultats/07_etiquettes.json
"""
import csv
import io
import json
import shutil
import statistics
import sys
import zipfile
from pathlib import Path

from accord import desaccords, fourchette, kappa
from annotation import ANNOTATION, CATEGORIES, COLONNES, fichier_reponses, lire_lot, lire_reponses
from faisabilite import RACINE, RESULTATS
from regles import REGLES

COPIE = RACINE / "data" / "colab" / "resultats_grand_modele.zip"


def lire(archive: zipfile.ZipFile, lot: str, attendues: set[str]) -> dict[str, dict]:
    """Réponses du grand modèle. Refuse un oubli, une annonce en trop ou une catégorie inconnue."""
    texte = archive.read(f"{lot}_grand_modele.csv").decode("utf-8")
    lignes = list(csv.DictReader(io.StringIO(texte)))
    reponses = {l["idweb"]: l for l in lignes}
    if len(lignes) != len(reponses) or set(reponses) != attendues:
        raise ValueError(f"{lot} : les annonces ne sont pas celles qui étaient attendues")
    if inconnues := {l["categorie"] for l in lignes} - set(CATEGORIES):
        raise ValueError(f"{lot} : catégories inconnues {inconnues}")
    return reponses


def corriger(categorie: str, origine: str) -> str:
    """Le grand modèle range dans « conseil » des missions sans rapport avec l'informatique.

    Si l'acheteur n'a mis ni mot-clé ni code informatique, un « conseil » devient « hors_sujet ».
    """
    return "hors_sujet" if categorie == "conseil" and origine == "hors_entree" else categorie


def enregistrer_reponses(lot: str, lignes: list[tuple[str, str, str]]) -> None:
    with open(fichier_reponses(lot, "grand_modele"), "w", encoding="utf-8", newline="") as f:
        ecrivain = csv.writer(f, lineterminator="\n")
        ecrivain.writerow(COLONNES)
        ecrivain.writerows([i, categorie, "", note] for i, categorie, note in lignes)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Indique le chemin de resultats_grand_modele.zip")
    with zipfile.ZipFile(sys.argv[1]) as z:
        petit_lot = lire(z, "petit_lot", {a["idweb"] for a in lire_lot("petit_lot")})
        entrainement = lire(z, "entrainement", {a["idweb"] for a in lire_lot("entrainement")})
        machine = z.read("machine.txt").decode("utf-8").splitlines()[0]
    with open(ANNOTATION / "entrainement_origine.csv", encoding="utf-8", newline="") as f:
        origines = {l["idweb"]: l["origine"] for l in csv.DictReader(f)}

    connues = lire_reponses("petit_lot", REGLES["accord"]["petit_lot_etiquete_par"])
    a = [connues[i]["categorie"] for i in petit_lot]
    b = [r["categorie"] for r in petit_lot.values()]
    accord = sum(x == y for x, y in zip(a, b))
    if accord / len(a) < REGLES["accord"]["accord_minimum_du_grand_modele"]:
        sys.exit(f"Accord trop faible : {accord} sur {len(a)}. Ces étiquettes ne doivent pas servir.")

    finales = {i: corriger(r["categorie"], origines[i]) for i, r in entrainement.items()}
    changees = {i for i in finales if finales[i] != entrainement[i]["categorie"]}
    enregistrer_reponses("petit_lot", [(i, r["categorie"], "") for i, r in petit_lot.items()])
    enregistrer_reponses("entrainement", [(i, c, "corrigée" if i in changees else "") for i, c in finales.items()])
    COPIE.parent.mkdir(parents=True, exist_ok=True)
    if Path(sys.argv[1]).resolve() != COPIE:
        shutil.copy(sys.argv[1], COPIE)

    secondes = [float(r["secondes"]) for r in [*petit_lot.values(), *entrainement.values()]]
    bas, haut = fourchette(a, b)
    resultat = {
        "modele": REGLES["grand_modele"]["nom"], "machine": machine,
        "petit_lot": {"annonces": len(a), "meme_reponse": accord, "kappa": round(kappa(a, b), 3),
                      "fourchette_kappa": [round(bas, 3), round(haut, 3)],
                      "confusions": {f"{x} et {y}": n for (x, y), n in desaccords(a, b)}},
        "entrainement": {
            "annonces": len(finales), "corrigees": len(changees),
            "par_categorie_et_origine": {c: {o: sum(finales[i] == c and origines[i] == o for i in finales)
                                             for o in REGLES["tirage"]["entrainement"]} for c in CATEGORIES}},
        # La médiane ignore le premier chargement du modèle, qui prend plusieurs minutes.
        "secondes_par_annonce": round(statistics.median(secondes), 2), "minutes_au_total": round(sum(secondes) / 60),
    }
    (RESULTATS / "07_etiquettes.json").write_text(
        json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resultat, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
