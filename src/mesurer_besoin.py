"""Mesure ce qu'un commercial devrait lire chaque jour, et le temps qu'il a pour répondre.

Usage : python src/mesurer_besoin.py
Résultat : docs/resultats/01_besoin.json
"""
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from statistics import median, quantiles

from boamp import exporter

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "docs" / "resultats" / "01_besoin.json"

# Douze mois complets, pour ne pas dépendre d'une saison.
DEBUT, FIN = date(2025, 12, 1), date(2026, 12, 1)  # la date de fin n'est pas comprise
CHAMPS = ["idweb", "dateparution", "datelimitereponse", "descripteur_libelle"]

# Filtre PROVISOIRE : le vrai filtre sera étudié pendant la faisabilité.
DESCRIPTEURS_INFORMATIQUES = {
    "Informatique (prestations de services)",
    "Informatique (matériel)",
    "Informatique (maintenance serveurs et réseaux)",
    "Informatique (assistance)",
    "Logiciel",
    "Progiciel",
    "Site internet",
}


def mois_entre(debut: date, fin: date) -> list[tuple[date, date]]:
    """Découpe une période en mois : [(1er du mois, 1er du mois suivant), ...]."""
    mois, courant = [], debut
    while courant < fin:
        suivant = date(courant.year + courant.month // 12, courant.month % 12 + 1, 1)
        mois.append((courant, suivant))
        courant = suivant
    return mois


def est_informatique(annonce: dict) -> bool:
    return bool(DESCRIPTEURS_INFORMATIQUES & set(annonce.get("descripteur_libelle") or []))


def delai_jours(annonce: dict) -> int | None:
    """Jours entre la publication et la date limite, ou None si la date limite manque."""
    if not annonce.get("datelimitereponse"):
        return None
    limite = date.fromisoformat(annonce["datelimitereponse"][:10])
    return (limite - date.fromisoformat(annonce["dateparution"][:10])).days


def jours_de_semaine(debut: date, fin: date) -> list[str]:
    """Tous les jours du lundi au vendredi, jours fériés compris."""
    jours = (debut + timedelta(days=i) for i in range((fin - debut).days))
    return [j.isoformat() for j in jours if j.weekday() < 5]


def resumer(annonces: list[dict], debut: date = DEBUT, fin: date = FIN) -> dict:
    par_jour = Counter(a["dateparution"][:10] for a in annonces)
    # Un jour sans annonce compte pour zéro : il ne doit pas disparaître de la médiane.
    en_semaine = [par_jour[jour] for jour in jours_de_semaine(debut, fin)]
    delais = [d for a in annonces if (d := delai_jours(a)) is not None]
    valides = [d for d in delais if d >= 0]
    q1, _, q3 = quantiles(valides, n=4)
    return {
        "annonces": len(annonces),
        "mediane_par_jour_de_semaine": median(en_semaine),
        "maximum_par_jour": max(par_jour.values()),
        "sans_date_limite": len(annonces) - len(delais),
        "date_limite_avant_publication": len(delais) - len(valides),
        "delai_median_jours": median(valides),
        "delai_moitie_centrale_jours": [q1, q3],
        "part_moins_de_15_jours": round(sum(d < 15 for d in valides) / len(valides), 3),
    }


def main() -> None:
    def telecharger(mois: tuple[date, date]) -> list[dict]:
        return exporter(
            CHAMPS,
            f"nature_libelle='Avis de marché' and dateparution>=date'{mois[0]}' and dateparution<date'{mois[1]}'",
        )

    with ThreadPoolExecutor(4) as equipe:
        lots = list(equipe.map(telecharger, mois_entre(DEBUT, FIN)))
    annonces = [a for lot in lots for a in lot]
    informatiques = [a for a in annonces if est_informatique(a)]
    resultat = {
        "mesure_le": date.today().isoformat(),
        "periode": [DEBUT.isoformat(), FIN.isoformat()],
        "numeros_distincts": len({a["idweb"] for a in annonces}),
        "tous_les_avis_de_marche": resumer(annonces),
        "descripteur_informatique_provisoire": resumer(informatiques),
    }
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resultat, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
