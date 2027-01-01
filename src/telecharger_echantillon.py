"""Télécharge l'échantillon de la faisabilité dans data/raw/.

Usage : python src/telecharger_echantillon.py
- 12 mois de fiches courtes (titre, dates, mots-clés, liens entre annonces) ;
- 2 mois complets avec la description et les codes CPV.
Un fichier déjà présent n'est pas téléchargé de nouveau.
"""
import gzip
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from boamp import exporter
from contenu import extraire, masquer
from mesurer_besoin import DEBUT, FIN, mois_entre

BRUT = Path(__file__).resolve().parent.parent / "data" / "raw"
CHAMPS = ["idweb", "contractfolderid", "objet", "famille", "nature_libelle", "nomacheteur", "dateparution",
          "datelimitereponse", "descripteur_libelle", "type_marche", "annonce_lie", "annonces_anterieures"]
# Deux saisons différentes, et pas les mois les plus récents : ils serviront au test final.
MOIS_COMPLETS = [date(2026, 2, 1), date(2026, 6, 1)]


def ecrire(chemin: Path, lignes: list[dict]) -> None:
    provisoire = chemin.with_suffix(".tmp")
    with gzip.open(provisoire, "wt", encoding="utf-8") as f:
        f.writelines(json.dumps(l, ensure_ascii=False) + "\n" for l in lignes)
    provisoire.replace(chemin)  # un arrêt en cours de route ne laisse pas de fichier à moitié écrit


def telecharger(tache: tuple[str, date, date]) -> str:
    genre, debut, fin = tache
    chemin = BRUT / f"{genre}_{debut:%Y-%m}.jsonl.gz"
    if chemin.exists():
        return f"déjà là  {chemin.name}"
    periode = f"dateparution>=date'{debut}' and dateparution<date'{fin}'"
    if genre == "fiches":
        lignes = [{**a, "objet": masquer(a.get("objet") or "")} for a in exporter(CHAMPS, periode)]
    else:
        annonces = exporter(["idweb", "donnees"], f"nature_libelle='Avis de marché' and {periode}")
        lignes = [{"idweb": a["idweb"], **extraire(a["donnees"])} for a in annonces]
    ecrire(chemin, lignes)
    return f"{len(lignes):6d}  {chemin.name}"


def tout_telecharger(mois_textes: list[tuple[date, date]], mois_fiches: list[tuple[date, date]]) -> None:
    BRUT.mkdir(parents=True, exist_ok=True)
    taches = [("textes", d, f) for d, f in mois_textes] + [("fiches", d, f) for d, f in mois_fiches]
    with ThreadPoolExecutor(4) as equipe:
        for message in equipe.map(telecharger, taches):
            print(message, flush=True)


def main() -> None:
    mois = mois_entre(DEBUT, FIN)
    tout_telecharger([(d, f) for d, f in mois if d in MOIS_COMPLETS], mois)


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
