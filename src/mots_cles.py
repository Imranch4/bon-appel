"""Applique la règle par mots-clés de config/mots_cles.toml et la note sur le petit lot.

Usage : python src/mots_cles.py            (les notes)
        python src/mots_cles.py erreurs    (les annonces mal classées, à lire après la première note)
        python src/mots_cles.py premiere   (enregistre les notes de la première version ; ou « corrigee »)
Résultat : docs/resultats/06_regle.json
"""
import json
import re
import sys
import tomllib
from pathlib import Path

from annotation import CATEGORIES
from faisabilite import RACINE, RESULTATS, normaliser
from regles import juger

FICHIER = RACINE / "config" / "mots_cles.toml"


def lire_regle(fichier: Path = FICHIER) -> dict:
    """Lit la règle et signale les fautes de frappe avec une phrase claire."""
    try:
        regle = tomllib.loads(fichier.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise ValueError(f"{fichier.name} est mal écrit (guillemet ou virgule oubliés ?) : {e}") from None
    for nom, liste in (("ordre", regle.get("ordre", [])), ("[mots]", list(regle.get("mots", {})))):
        if sorted(liste) != sorted(CATEGORIES):
            raise ValueError(f"{nom} doit contenir une seule fois chaque catégorie : {', '.join(CATEGORIES)}")
    for categorie, mots in regle["mots"].items():
        for mot in mots:
            if not normaliser(mot):
                raise ValueError(f"Mot vide dans {categorie}")
            if "*" in mot.strip()[:-1]:
                raise ValueError(f"« * » se met seulement à la fin : {mot} dans {categorie}")
    return regle


def motif(mots: list[str]) -> re.Pattern | None:
    """Une seule recherche pour tous les mots d'une catégorie. « * » accepte toutes les fins de mot."""
    if not mots:
        return None
    # Les plus longs d'abord, pour afficher le mot-clé le plus précis.
    morceaux = [normaliser(m) + (r"\w*" if m.strip().endswith("*") else "") for m in sorted(mots, key=len, reverse=True)]
    return re.compile(r"\b(?:" + "|".join(morceaux) + r")\b")


def preparer(regle: dict) -> tuple[list[tuple[str, re.Pattern]], bool]:
    motifs = [(c, m) for c in regle["ordre"] if (m := motif(regle["mots"][c]))]
    return motifs, regle.get("titre_d_abord", False)


def classer(annonce: dict, prete: tuple) -> tuple[str, str | None]:
    """(catégorie, mot trouvé). Sans aucun mot trouvé : hors sujet."""
    motifs, titre_d_abord = prete
    titre, description = normaliser(annonce["objet"]), normaliser(annonce["description"])
    # « | » empêche de trouver une expression à cheval sur le titre et la description.
    for texte in ([titre, description] if titre_d_abord else [f"{titre} | {description}"]):
        for categorie, m in motifs:
            if trouve := m.search(texte):
                return categorie, trouve.group()
    return "hors_sujet", None


def enregistrer_notes(version: str, notes: dict) -> None:
    chemin = RESULTATS / "06_regle.json"
    resume = json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {}
    resume[version] = notes
    chemin.write_text(json.dumps(resume, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    from annotation import ANNOTATION
    from notes import CODES, afficher, ecart, en_nombres, noter, petit_lot

    action = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        regle = lire_regle()
    except ValueError as e:
        sys.exit(str(e))
    if not any(regle["mots"].values()):
        sys.exit("La règle est vide : écris tes mots dans config/mots_cles.toml, puis relance.")
    annonces, vrai, origines, poids = petit_lot()
    prete = preparer(regle)
    reponses = [classer(a, prete) for a in annonces]
    predit = en_nombres([categorie for categorie, _ in reponses])
    if action == "erreurs":
        for a, v, (categorie, mot) in zip(annonces, vrai, reponses):
            if CODES[v] != categorie:
                print(f"- {a['objet'][:110]}\n    attendu : {CODES[v]}, trouvé : {categorie} (mot : {mot or 'aucun'})")
        print(f"\n{(vrai != predit).sum()} erreurs sur {len(vrai)}")
        return
    print(f"{sum(map(len, regle['mots'].values()))} mots-clés, {len(vrai)} annonces du petit lot (étiquetées par un modèle d'IA)")
    notes = noter(vrai, [predit], origines, poids)
    afficher("Règle par mots-clés", notes)
    resume = {"mots_cles": sum(map(len, regle["mots"].values())), **notes}
    if action == "corrigee":
        # Cette version a été écrite après lecture des erreurs sur ces mêmes annonces : la comparer à
        # TF-IDF, noté sur des annonces jamais vues, serait injuste.
        print("\nNote trop optimiste : la règle a été corrigée sur ces annonces. Pas de comparaison avec TF-IDF.")
        enregistrer_notes(action, resume)
        return
    tfidf = json.loads((ANNOTATION / "petit_lot_tfidf.json").read_text(encoding="utf-8"))
    series = [en_nombres([tfidf[a["idweb"]][k] for a in annonces]) for k in range(len(tfidf[annonces[0]["idweb"]]))]
    difference, bas, haut = ecart(vrai, [predit], series)
    verdict = juger(bas, haut)
    print(f"\nRègle (A) moins TF-IDF (B) : {difference:+.2f} (entre {bas:+.2f} et {haut:+.2f}) : {verdict}")
    if action == "premiere":
        enregistrer_notes(action, {**resume, "ecart_avec_tfidf": [round(x, 3) for x in (difference, bas, haut)],
                                   "verdict": verdict})


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
