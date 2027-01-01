"""Mesure ce que l'application devra faire chaque matin, avant de choisir l'architecture.

1. Combien de temps faut-il pour télécharger et filtrer la liste du matin ?
2. À quelle heure les annonces d'un jour sont-elles en ligne ?

Usage : python src/mesurer_journee.py   (environ une minute)
Résultats : docs/resultats/04_journee.json
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from statistics import median

from boamp import decompresser, demander
from faisabilite import RESULTATS
from journee import PARIS, avis_du_matin
from mesurer_besoin import DEBUT, FIN, jours_de_semaine, mois_entre

# L'ancienne version de l'API donne aussi l'heure d'enregistrement de chaque annonce.
API_V1 = "https://boamp-datadila.opendatasoft.com/api/records/1.0/search/"
HEURES = (8, 9, 12, 18)
SEMAINES_OBSERVEES = 4


def jour_le_plus_charge() -> date:
    reponse = demander("records", {
        "select": "dateparution, count(*) as n", "group_by": "dateparution", "order_by": "n desc", "limit": 1,
        "where": f"nature_libelle='Avis de marché' and dateparution>=date'{DEBUT}' and dateparution<date'{FIN}'",
    }, json.loads)
    return date.fromisoformat(reponse["results"][0]["dateparution"][:10])


def essayer(matin: date) -> dict:
    debut = time.perf_counter()
    avis = avis_du_matin(matin)
    return {"matin": matin.isoformat(), "avis": len(avis), "gardes": sum(a["gardee"] for a in avis),
            "secondes": round(time.perf_counter() - debut, 1)}


def heures_d_arrivee(jour: date) -> list[datetime]:
    """Heure de Paris à laquelle chaque avis du jour a été enregistré pour la dernière fois."""
    adresse = API_V1 + "?" + urllib.parse.urlencode(
        {"dataset": "boamp", "q": f"dateparution={jour}", "rows": 1000, "fields": "nature_libelle"})
    with urllib.request.urlopen(adresse, timeout=60) as reponse:
        contenu = json.loads(decompresser(reponse.read()))
    assert contenu["nhits"] <= 1000, "une journée ne tient pas dans une seule réponse"
    return [datetime.fromisoformat(r["record_timestamp"]).astimezone(PARIS).replace(tzinfo=None)
            for r in contenu["records"] if r["fields"].get("nature_libelle") == "Avis de marché"]


def part_en_ligne(arrivees: dict[date, list[datetime]], heure: int) -> int:
    """Pourcentage des avis déjà en ligne à cette heure, le jour de leur parution."""
    en_ligne = sum(a < datetime(j.year, j.month, j.day, heure) for j, liste in arrivees.items() for a in liste)
    return round(100 * en_ligne / sum(map(len, arrivees.values())))


def main() -> None:
    # Le deuxième mardi d'un mois sur deux, puis le lendemain du jour le plus chargé.
    matins = [next(d + timedelta(n) for n in range(7, 14) if (d + timedelta(n)).weekday() == 1)
              for d, _ in mois_entre(DEBUT, FIN)[::2]]
    charge = jour_le_plus_charge()
    # L'un après l'autre : en même temps, les durées mesurées seraient fausses.
    essais = [essayer(m) for m in [*matins, charge + timedelta(days=1)]]

    hier = date.today() - timedelta(days=1)
    jours = [date.fromisoformat(j) for j in jours_de_semaine(hier - timedelta(weeks=SEMAINES_OBSERVEES), hier)]
    with ThreadPoolExecutor(3) as equipe:
        arrivees = dict(zip(jours, equipe.map(heures_d_arrivee, jours)))

    resultat = {
        "mesure_le": date.today().isoformat(),
        "matins_essayes": essais,
        "secondes_mediane": median(e["secondes"] for e in essais),
        "secondes_maximum": max(e["secondes"] for e in essais),
        "gardes_mediane": median(e["gardes"] for e in essais),
        "gardes_maximum": max(e["gardes"] for e in essais),
        "arrivee": {
            "du": jours[0].isoformat(), "au": jours[-1].isoformat(), "jours_de_semaine": len(jours),
            "avis": sum(map(len, arrivees.values())),
            "pourcentage_en_ligne": {f"{h} h": part_en_ligne(arrivees, h) for h in HEURES},
            "enregistres_le_jour_meme": round(100 * sum(
                a.date() <= j for j, liste in arrivees.items() for a in liste) / sum(map(len, arrivees.values()))),
        },
    }
    (RESULTATS / "04_journee.json").write_text(
        json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resultat, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
