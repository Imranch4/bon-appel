"""Répond à la question : les données permettent-elles de faire le projet ?

Usage : python src/faisabilite.py   (après src/telecharger_echantillon.py)
Résultats : docs/resultats/02_faisabilite.json et 02_par_mois.csv
"""
import csv
import json
import sys
from collections import Counter
from datetime import date
from statistics import median

import duckdb

from boamp import compter
from contenu import normaliser
from mesurer_besoin import DEBUT, DESCRIPTEURS_INFORMATIQUES, FIN, jours_de_semaine, mois_entre
from regles import RACINE
from telecharger_echantillon import BRUT, MOIS_COMPLETS

RESULTATS = RACINE / "docs" / "resultats"
# Sous cette longueur, titre compris, une description ne dit presque rien du marché.
TEXTE_COURT = 100


def former_groupes(annonces: list[dict]) -> dict[str, str]:
    """Renvoie {numéro d'annonce: numéro du groupe}.

    Deux annonces sont dans le même groupe si l'une cite l'autre (correction, résultat),
    si elles ont le même numéro de dossier, ou le même titre et le même acheteur.
    Un groupe restera entier du même côté : entraînement ou test.
    """
    parent: dict[str, str] = {}

    def chef(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]  # raccourcit le chemin pour la prochaine fois
            x = parent[x]
        return x

    for a in annonces:
        moi = "annonce:" + a["idweb"]
        liens = ["annonce:" + autre for autre in a.get("annonce_lie") or []]
        if a.get("contractfolderid"):
            liens.append(f"dossier:{a['contractfolderid']}")
        titre = normaliser(a.get("objet"))
        if titre and a.get("nomacheteur"):
            liens.append(f"titre:{normaliser(a['nomacheteur'])}|{titre}")
        chef(moi)
        for lien in liens:
            parent[chef(lien)] = chef(moi)
    return {a["idweb"]: chef("annonce:" + a["idweb"]) for a in annonces}


def charger(mois_fiches: list[date] | None = None, mois_textes: list[date] | None = None) -> duckdb.DuckDBPyConnection:
    """Ouvre les annonces dans DuckDB. Sans précision : les mois de l'étude de faisabilité."""
    base = duckdb.connect()
    for table, mois in (("fiches", mois_fiches or [d for d, _ in mois_entre(DEBUT, FIN)]),
                        ("textes", mois_textes or MOIS_COMPLETS)):
        base.execute(
            f"create table {table} as select * from read_json(?, format='newline_delimited', "
            "union_by_name=true, sample_size=-1)", [[str(BRUT / f"{table}_{m:%Y-%m}.jsonl.gz") for m in mois]])
    base.execute("create table descripteurs as select unnest(?) as nom", [sorted(DESCRIPTEURS_INFORMATIQUES)])
    base.execute("""
        create view avis as
        select *, coalesce(list_has_any(descripteur_libelle, (select list(nom) from descripteurs)), false) as mot_cle,
               coalesce(len(annonce_lie), 0) > 0 as correction
        from fiches where nature_libelle = 'Avis de marché'""")
    base.execute("""
        create view complet as
        select avis.*, forme, description, cpv_principal, nb_lots,
               coalesce(cpv_principal[1:2] in ('72', '48'), false) as cpv_informatique
        from avis join textes using (idweb)""")
    return base


def lignes(base, requete: str) -> list[dict]:
    curseur = base.execute(requete)
    noms = [c[0] for c in curseur.description]
    return [dict(zip(noms, l)) for l in curseur.fetchall()]


def premieres_parutions(annonces: list[dict], groupes: dict[str, str]) -> dict[str, date]:
    """Pour chaque groupe, la date de sa toute première annonce."""
    premiers: dict[str, date] = {}
    for a in annonces:
        g = groupes[a["idweb"]]
        premiers[g] = min(premiers.get(g, a["dateparution"]), a["dateparution"])
    return premiers


def compter_marches(annonces: list[dict], groupes: dict[str, str]) -> dict:
    """Avis publiés, corrections, puis marchés distincts à leur première parution."""
    premiers = premieres_parutions(annonces, groupes)
    par_jour = Counter(d.isoformat() for d in premiers.values())
    return {
        "avis": len(annonces),
        "corrections_publiees_comme_avis": sum(a["correction"] for a in annonces),
        "marches_distincts": len(premiers),
        "nouveaux_marches_par_jour_de_semaine": median(par_jour[j] for j in jours_de_semaine(DEBUT, FIN)),
    }


def borne_haute(vus: int, taille: int) -> float:
    """Part maximale compatible avec zéro cas vu sur `taille` tirages (confiance de 95 %)."""
    assert vus == 0, "calcul prévu seulement quand aucun cas n'a été vu"
    return 1 - 0.05 ** (1 / taille)


def main() -> None:
    base = charger()
    fiches = lignes(base, "select idweb, objet, nomacheteur, contractfolderid, annonce_lie from fiches")
    groupes = former_groupes(fiches)
    avis = lignes(base, "select idweb, dateparution, mot_cle, correction from avis")
    informatiques = [a for a in avis if a["mot_cle"]]

    mois = []
    for m in sorted({a["dateparution"].strftime("%Y-%m") for a in avis}):
        du_mois = [a for a in informatiques if a["dateparution"].strftime("%Y-%m") == m]
        mois.append({"mois": m, "avis_informatiques": len(du_mois),
                     "corrections": sum(a["correction"] for a in du_mois),
                     "marches_distincts": len({groupes[a["idweb"]] for a in du_mois})})
    with open(RESULTATS / "02_par_mois.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(mois[0]), lineterminator="\n")
        ecrivain.writeheader()
        ecrivain.writerows(mois)

    lecture = list(csv.DictReader(open(RESULTATS / "02_lecture.csv", encoding="utf-8")))
    lu = {g: {"lus": sum(l["groupe"] == g for l in lecture),
              **{f"informatique_{v}": sum(l["groupe"] == g and l["informatique"] == v for l in lecture)
                 for v in ("oui", "doute", "non")},
              "data_ia_oui": sum(l["groupe"] == g and l["data_ia"] == "oui" for l in lecture)}
          for g in ("mot_cle", "cpv_seul", "ni_l_un_ni_l_autre")}
    # Annonces distinctes (titre et acheteur) des deux mois complets, dans les mêmes trois groupes.
    tailles = lignes(base, """
        select case when mot_cle then 'mot_cle' when cpv_informatique then 'cpv_seul'
                    else 'ni_l_un_ni_l_autre' end as groupe,
               count(distinct (lower(objet), nomacheteur)) as annonces
        from complet group by 1""")
    for t in tailles:
        lu[t["groupe"]]["annonces_distinctes"] = t["annonces"]
    reste = lu["ni_l_un_ni_l_autre"]
    reste["maximum_informatique"] = round(
        borne_haute(reste["informatique_oui"], reste["lus"]) * reste["annonces_distinctes"])

    tailles_groupes = Counter(groupes.values())
    resultat = {
        "mesure_le": date.today().isoformat(),
        "periode": [DEBUT.isoformat(), FIN.isoformat()],
        "toutes_les_annonces": len(fiches),
        "tous_les_avis": compter_marches(avis, groupes),
        "avis_informatiques": compter_marches(informatiques, groupes),
        "plus_grand_groupe": max(tailles_groupes.values()),
        "rectificatifs_a_part": base.execute(
            "select count(*) from fiches where nature_libelle = 'Rectificatif'").fetchone()[0],
        "avis_informatiques_par_an": {
            an: compter(f"nature_libelle='Avis de marché' and dateparution>=date'{an}-01-01' and "
                        f"dateparution<date'{an + 1}-01-01' and ("
                        + " or ".join(f'descripteur_libelle="{d}"' for d in sorted(DESCRIPTEURS_INFORMATIQUES)) + ")")
            for an in (2024, 2025)},
        "deux_mois_complets": lignes(base, f"""
            select mot_cle, count(*) as avis, count(*) filter (cpv_principal is null) as sans_cpv,
                   count(*) filter (cpv_informatique) as cpv_72_ou_48,
                   median(len(description))::int as longueur_mediane,
                   count(*) filter (len(description) < {TEXTE_COURT}) as textes_courts
            from complet group by 1 order by 1 desc"""),
        "lecture_de_titres": lu,
    }
    (RESULTATS / "02_faisabilite.json").write_text(
        json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resultat, ensure_ascii=False, indent=2))
    print((RESULTATS / "02_par_mois.csv").read_text(encoding="utf-8"))


if __name__ == "__main__":
    # La console Windows n'est pas toujours en UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
