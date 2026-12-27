"""Accueil : l'état des quatre services."""
import streamlit as st

from dashboard import commun

st.title("Tableau de bord")
etats = [commun.etat_sentiment(), commun.etat_rag(), commun.etat_ollama(), commun.etat_mlflow()]
for colonne, etat in zip(st.columns(4), etats):
    with colonne.container(border=True):
        st.subheader(etat.titre)
        (st.success if etat.ok else st.error)(etat.detail)
        if not etat.ok:
            st.code(etat.commande, language="powershell")
st.button("Actualiser")
