"""Page pour étiqueter les annonces. Elle tourne seulement sur le PC.

Usage : .venv\\Scripts\\streamlit run app\\annoter.py --server.address localhost
La page ne montre ni l'origine de l'annonce, ni la réponse d'un modèle, ni celle de l'autre personne.
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from annotation import (CATEGORIES, GUIDE, enregistrer, lire_lot, lire_reponses,  # noqa: E402
                        premiere_sans_reponse, raison_du_verrou)
from affichage import texte_simple  # noqa: E402

LOT = "test"  # le petit lot est déjà étiqueté
PERSONNES = {"personne_1": "Première personne", "personne_2": "Deuxième personne"}

st.set_page_config(page_title="Bon Appel : annotation", page_icon="🏷️", layout="wide")

with st.sidebar:
    personne = st.radio("Qui étiquette ?", PERSONNES, format_func=PERSONNES.get)

verrou = raison_du_verrou()
if verrou:
    st.info(verrou, icon="🔒")
    st.stop()
annonces = lire_lot(LOT, personne)
if not annonces:
    st.warning(f"Ce lot n'est pas encore tiré. Dans le terminal : `.venv\\Scripts\\python src\\tirer_lot.py {LOT}`")
    st.stop()

reponses = lire_reponses(LOT, personne)
cle = f"position_{LOT}_{personne}"  # une position par lot et par personne
if cle not in st.session_state:
    a_faire = premiere_sans_reponse(annonces, reponses)
    st.session_state[cle] = len(annonces) - 1 if a_faire is None else a_faire
position = st.session_state[cle]
annonce = annonces[position]
idweb = annonce["idweb"]
deja = reponses.get(idweb, {})


def aller(vers: int) -> None:
    st.session_state[cle] = max(0, min(len(annonces) - 1, vers))


def repondre(categorie: str) -> None:
    """Enregistre tout de suite, puis passe à l'annonce suivante."""
    try:
        enregistrer(LOT, personne, idweb, categorie, st.session_state[f"doute_{LOT}_{idweb}"],
                    st.session_state[f"note_{LOT}_{idweb}"])
    except PermissionError:  # le fichier est ouvert dans Excel
        st.session_state["erreur"] = "Réponse non enregistrée : ferme le fichier de réponses, puis recommence."
        return
    aller(position + 1)


with st.sidebar:
    st.progress(len(reponses) / len(annonces), f"Étiquetées : {len(reponses)} sur {len(annonces)}")
    a_faire = premiere_sans_reponse(annonces, reponses)
    if a_faire is None:
        st.success("Lot terminé. Tu peux encore corriger tes réponses.")
    else:
        st.button("Première annonce sans réponse", on_click=aller, args=(a_faire,), width="stretch")
    hesitations = [i for i, a in enumerate(annonces) if reponses.get(a["idweb"], {}).get("hesitation")]
    if hesitations:
        choix = st.selectbox(f"Revoir une hésitation ({len(hesitations)})", hesitations, index=None,
                             format_func=lambda i: f"n° {i + 1} : {annonces[i]['objet'][:60]}", placeholder="Choisir")
        if choix is not None:
            st.button("Aller à cette annonce", on_click=aller, args=(choix,), width="stretch")
    st.caption("Chaque réponse est enregistrée tout de suite. Tu peux fermer la page et reprendre plus tard.")

if erreur := st.session_state.pop("erreur", None):
    st.error(erreur)

gauche, droite = st.columns([3, 2], gap="large")
with gauche:
    st.caption(f"Annonce {position + 1} sur {len(annonces)}. À quelle équipe Camille la transmettrait-elle ?")
    with st.container(border=True, height=360):
        titre = annonce["objet"].strip()
        st.markdown(f"**{texte_simple(titre)}**")
        # La description commence souvent par répéter le titre.
        suite = annonce["description"].strip()
        suite = suite[len(titre):].strip() if suite.lower().startswith(titre.lower()) else suite
        st.text(suite or "Pas de description en plus du titre.")

    colonnes = st.columns(3)
    for n, (code, nom) in enumerate(CATEGORIES.items(), 1):
        colonnes[(n - 1) % 3].button(
            nom, key=f"{code}_{LOT}_{idweb}", on_click=repondre, args=(code,), shortcut=str(n), width="stretch",
            type="primary" if deja.get("categorie") == code else "secondary")
    st.checkbox("J'hésite (à cocher avant de choisir)", value=bool(deja.get("hesitation")), key=f"doute_{LOT}_{idweb}")
    st.text_input("Pourquoi ? Quelle règle manque ? (facultatif)", value=deja.get("note", ""), key=f"note_{LOT}_{idweb}")

    avant, apres = st.columns(2)
    avant.button("Annonce précédente", on_click=aller, args=(position - 1,), disabled=position == 0, width="stretch")
    apres.button("Annonce suivante", on_click=aller, args=(position + 1,), disabled=position == len(annonces) - 1,
                 width="stretch")

with droite:
    guide = GUIDE.read_text(encoding="utf-8").replace("\n### ", "\n##### ")  # titres plus petits
    parties = {t.split("\n", 1)[0]: t.split("\n", 1)[1] for t in guide.split("\n## ")[1:]}
    with st.container(border=True, height=620):
        st.markdown("**Mon guide**")
        categories, regles, exemples = st.tabs(["Catégories", "Quand on hésite", "Exemples"])
        categories.markdown(parties["Les catégories"])
        regles.markdown(parties["Quand on hésite"] + "\n\n**Quand le texte est trop vague**\n\n"
                        + parties["Quand le texte est trop vague"])
        exemples.markdown(parties["Douze vrais cas pour tester le guide"])
