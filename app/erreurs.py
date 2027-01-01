"""Page pour lire 30 erreurs du test, puis choisir la méthode finale. Elle tourne seulement sur le PC.

Usage : .venv\\Scripts\\streamlit run app\\erreurs.py --server.address localhost
"""
import json
import sys
from collections import Counter
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from analyser_erreurs import (CAUSES, MODELES_COMPARES, consequence, enregistrer_cause, lire_causes,  # noqa: E402
                              lire_resultats, tirer_erreurs)
from affichage import texte_simple  # noqa: E402
from annotation import ANNOTATION, CATEGORIES, lire_lot, lire_reponses  # noqa: E402
from evaluer import METHODES  # noqa: E402

CHOIX = ANNOTATION / "choix_final.json"
COULEURS = {"Bonne réponse": "green", "Marché manqué": "red", "Annonce inutile": "orange", "Mauvaise catégorie": "orange"}

st.set_page_config(page_title="Bon Appel : erreurs", page_icon="🔎", layout="wide")

annonces = {a["idweb"]: a for a in lire_lot("test")}
if not annonces:
    st.warning("Les annonces de test ne sont pas sur ce PC.")
    st.stop()
erreurs, jury, causes = tirer_erreurs(lire_resultats()), lire_reponses("test", "jury"), lire_causes()
restantes = [i for i, e in enumerate(erreurs) if e["idweb"] not in causes]
if "position" not in st.session_state:
    st.session_state["position"] = restantes[0] if restantes else len(erreurs)
position = st.session_state["position"]  # après la dernière annonce : le bilan


def aller(vers: int) -> None:
    st.session_state["position"] = max(0, min(len(erreurs), vers))


def repondre(idweb: str, cause: str) -> None:
    """Enregistre tout de suite, puis passe à l'annonce suivante."""
    try:
        enregistrer_cause(idweb, cause, st.session_state[f"note_{idweb}"])
    except PermissionError:  # le fichier est ouvert dans Excel
        st.session_state["probleme"] = "Réponse non enregistrée : ferme le fichier erreurs_causes.csv, puis recommence."
        return
    aller(position + 1)


with st.sidebar:
    st.progress(len(causes) / len(erreurs), f"Lues : {len(causes)} sur {len(erreurs)}")
    if restantes:
        st.button("Première erreur sans réponse", on_click=aller, args=(restantes[0],), width="stretch")
    st.button("Bilan et choix final", on_click=aller, args=(len(erreurs),), width="stretch")
    st.caption("Chaque réponse est enregistrée tout de suite. Tu peux fermer la page et reprendre plus tard.")

if probleme := st.session_state.pop("probleme", None):
    st.error(probleme)

if position < len(erreurs):
    erreur = erreurs[position]
    idweb, attendue = erreur["idweb"], erreur["etiquette"]
    annonce, deja = annonces[idweb], causes.get(idweb, {})
    gauche, droite = st.columns([3, 2], gap="large")
    with gauche:
        st.caption(f"Erreur {position + 1} sur {len(erreurs)}")
        with st.container(border=True, height=380):
            titre = annonce["objet"].strip()
            st.markdown(f"**{texte_simple(titre)}**")
            # La description commence souvent par répéter le titre.
            suite = annonce["description"].strip()
            suite = suite[len(titre):].strip() if suite.lower().startswith(titre.lower()) else suite
            st.text(suite or "Pas de description en plus du titre.")
        avant, apres = st.columns(2)
        avant.button("Erreur précédente", on_click=aller, args=(position - 1,), disabled=position == 0, width="stretch")
        apres.button("Passer", on_click=aller, args=(position + 1,), width="stretch")
    with droite:
        st.markdown(f"Réponse attendue : **{CATEGORIES[attendue]}** (jury : {jury[idweb]['note']})")
        st.table([{"Méthode": METHODES[m], "Réponse": CATEGORIES[erreur[m]],
                   "Conséquence": f":{COULEURS[c]}[{c}]"} for m in MODELES_COMPARES
                  for c in [consequence(attendue, erreur[m])]])
        st.text_input("Le mot ou la phrase en cause (facultatif, à écrire avant de choisir)", value=deja.get("note", ""),
                      key=f"note_{idweb}")
        st.markdown("**D'où vient l'erreur ?**")
        for n, (code, nom) in enumerate(CAUSES.items(), 1):
            st.button(nom, key=f"{code}_{idweb}", on_click=repondre, args=(idweb, code), shortcut=str(n), width="stretch",
                      type="primary" if deja.get("cause") == code else "secondary")
    st.stop()

st.subheader("Bilan")
if restantes:
    st.info(f"Il reste {len(restantes)} erreurs à lire.")
gauche, droite = st.columns(2, gap="large")
with gauche:
    st.markdown("**Causes**")
    compte = Counter(c["cause"] for c in causes.values())
    st.table([{"Cause": nom, "Annonces": compte[code]} for code, nom in CAUSES.items()])
with droite:
    st.markdown("**Conséquences dans ces annonces**")
    st.table([{"Méthode": METHODES[m], **{c: sum(consequence(e["etiquette"], e[m]) == c for e in erreurs) for c in COULEURS}}
              for m in MODELES_COMPARES])

st.subheader("Choix final")
st.markdown("""Avant de choisir, réponds à ces questions :

1. Pour un commercial, quelle erreur coûte le plus cher : un marché manqué, ou une annonce inutile à lire ?
2. Combien d'annonces faut-il trier par mois ? Combien coûterait alors chaque méthode ?
3. De quelle machine chaque méthode a-t-elle besoin ? Est-ce possible gratuitement ?
4. Que dit la règle écrite avant le test sur TF-IDF et le petit modèle ?

Les notes, les temps et les prix sont dans `docs/09_evaluation.md`.""")
ancien = json.loads(CHOIX.read_text(encoding="utf-8")) if CHOIX.exists() else {}
methode = st.radio("Méthode retenue pour l'application", METHODES, format_func=METHODES.get,
                   index=list(METHODES).index(ancien["methode"]) if ancien else None)
raison = st.text_area("Pourquoi ? Deux ou trois phrases", value=ancien.get("raison", ""))
if st.button("Enregistrer mon choix", type="primary", disabled=methode is None or not raison.strip()):
    CHOIX.write_text(json.dumps({"methode": methode, "raison": raison.strip()}, ensure_ascii=False, indent=2), encoding="utf-8")
    st.success("Choix enregistré.")
