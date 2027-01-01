"""La page du matin : les marchés publics informatiques, rangés par catégorie.

Usage simple : .venv\\Scripts\\streamlit run app\\page.py --server.address localhost
Avec le service : lancer src/service.py, puis donner son adresse dans la variable ADRESSE_SERVICE.
"""
import json
import logging
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from affichage import date_limite, jour, ordre, texte_simple  # noqa: E402
from journee import PARIS  # noqa: E402
from liste import BoampIndisponible, DateRefusee, Listes, aujourd_hui  # noqa: E402
from regles import CATEGORIES, REGLES  # noqa: E402

SERVICE = os.environ.get("ADRESSE_SERVICE", "").rstrip("/")
COULEURS = {"data_ia": "violet", "logiciel": "blue", "infrastructure": "green", "cybersecurite": "red",
            "conseil": "orange", "hors_sujet": "gray"}
# Réponses justes sur 10 au test final, niveau par niveau (docs/10_application.md).
JUSTES_SUR_10 = {"haute": 9, "moyenne": 7, "basse": 4}

st.set_page_config(page_title="Bon Appel : les marchés du matin", page_icon="📬", layout="centered")


@st.cache_resource(show_spinner=False)
def listes_sans_service() -> Listes:
    return Listes()


def demander_la_liste(matin: date) -> dict:
    """Passe par le service s'il a une adresse. Sinon, la page fait elle-même le tri."""
    if not SERVICE:
        return listes_sans_service().du_matin(matin)
    try:
        with urllib.request.urlopen(f"{SERVICE}/annonces?{urllib.parse.urlencode({'matin': matin})}", timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise BoampIndisponible(json.load(e)["detail"]) from e
    except OSError as e:
        raise BoampIndisponible("Le service de tri ne répond pas. Réessaie dans quelques minutes.") from e


def montrer(annonce: dict, maintenant: datetime) -> None:
    with st.container(border=True):
        titre = texte_simple(annonce["titre"])
        etiquettes = [f":{COULEURS[annonce['categorie']]}-badge[{CATEGORIES[annonce['categorie']]}]",
                      f":gray-badge[Confiance {annonce['niveau']}]"]
        if annonce["correction"]:
            etiquettes.append(":gray-badge[Mise à jour d'une annonce]")
        # Deux espaces avant un retour à la ligne : une seule carte compacte, au lieu de quatre paragraphes.
        st.markdown("  \n".join([
            f"**[{titre}]({annonce['lien']})**" if annonce["lien"] else f"**{titre}**", texte_simple(annonce["acheteur"]),
            date_limite(annonce["date_limite"], maintenant), " ".join(etiquettes)]))


def section(titre: str, annonces: list[dict], maintenant: datetime, explication: str = "") -> None:
    st.subheader(f"{titre} ({len(annonces)})")
    if explication:
        st.caption(explication)
    for a in sorted(annonces, key=lambda a: ordre(a["date_limite"], maintenant)):
        montrer(a, maintenant)


def page() -> None:
    st.title("Bon Appel")
    st.markdown("Les nouveaux marchés publics informatiques, rangés par catégorie.")

    present = aujourd_hui()
    matin = st.date_input("Matin du", value=present, max_value=present, format="DD/MM/YYYY",
                          min_value=present - timedelta(days=REGLES["application"]["jours_visibles"]))
    try:
        with st.spinner("Lecture des annonces du BOAMP…"):
            liste = demander_la_liste(matin)
    except (BoampIndisponible, DateRefusee) as e:
        st.error(str(e))
        st.button("Réessayer")
        return

    maintenant = datetime.now(PARIS)
    depuis, prepare = date.fromisoformat(liste["depuis"]), datetime.fromisoformat(liste["prepare_a"])
    st.caption(f"{liste['avis_lus']} avis de marché lus, parus du {jour(depuis)} au {jour(matin)}. "
               f"Liste préparée le {jour(prepare)} à {prepare:%H:%M}.")
    if liste["ancienne"]:
        st.warning("Le BOAMP ne répond pas. Cette liste est la dernière reçue.")

    proposees = [a for a in liste["annonces"] if a["categorie"] != "hors_sujet"]
    a_verifier = [a for a in liste["annonces"] if a["a_verifier"]]
    ecartees = [a for a in liste["annonces"] if a["categorie"] == "hors_sujet" and not a["a_verifier"]]

    compte = Counter(a["categorie"] for a in proposees)
    choix = st.pills("Catégories", [c for c in CATEGORIES if compte[c]], selection_mode="multi",
                     format_func=lambda c: f"{CATEGORIES[c]} ({compte[c]})") if proposees else []
    visibles = [a for a in proposees if not choix or a["categorie"] in choix]
    section("Marchés proposés", visibles, maintenant)
    if not proposees:
        st.info("Aucun nouveau marché informatique pour ce matin.")
    if a_verifier:
        section("À vérifier", a_verifier, maintenant, "Rangées hors sujet, mais sans certitude. Un coup d'œil au titre suffit souvent.")
    if ecartees:
        with st.expander(f"Annonces écartées ({len(ecartees)})"):
            for a in ecartees:
                montrer(a, maintenant)

    with st.expander("Peut-on faire confiance à ce tri ?"):
        st.markdown("\n".join([
            "Le tri est automatique et il se trompe. Sur des annonces jamais vues, la catégorie était juste :",
            *(f"- confiance {n} : environ {x} fois sur 10 ;" for n, x in JUSTES_SUR_10.items()),
            "", "Ces réponses justes viennent d'un jury de modèles d'IA, sans relecture humaine. Avant de répondre à un marché, "
            "lis toujours l'annonce officielle : elle seule fait foi."]))
    st.caption("Source : [BOAMP](https://www.boamp.fr), publié par la DILA sous Licence Ouverte. "
               "Projet personnel, sans lien officiel avec la DILA.")


try:
    page()
except Exception:  # un hébergeur peut imposer d'afficher le code des erreurs : la page ne lui en laisse pas l'occasion
    logging.exception("La page n'a pas pu s'afficher")
    st.error("Un problème est survenu. Réessaie dans quelques minutes.")
