"""Sentiment : un avis, ou un lot CSV."""
import time

import pandas as pd
import streamlit as st

from dashboard import commun
from ui import client

st.title("Sentiment")
onglet_avis, onglet_lot = st.tabs(["Un avis", "Un lot CSV"])

with onglet_avis:
    texte = st.text_area("Avis client")
    if st.button("Analyser"):
        debut = time.perf_counter()
        with commun.session_sentiment() as s:
            r = client.predire(s, texte)
        latence = (time.perf_counter() - debut) * 1000
        if r.ok:
            a, b, c = st.columns(3)
            a.metric("Verdict", client.VERDICTS[r.label])
            b.metric("Confiance", f"{r.score:.0%}")
            c.metric("Latence", f"{latence:.0f} ms")
        else:
            st.error(r.message)

with onglet_lot:
    fichier = st.file_uploader("Fichier CSV avec une colonne text", type="csv")
    if fichier is not None:
        donnees = pd.read_csv(fichier)
        if "text" not in donnees.columns:
            st.error("Le fichier doit contenir une colonne « text ».")
        else:
            textes = donnees["text"].fillna("").astype(str).tolist()
            with st.spinner("Analyse en cours..."), commun.session_sentiment() as s:
                reponses = client.predire_lot(s, textes)
            st.dataframe(pd.DataFrame({
                "text": textes,
                "verdict": [client.VERDICTS[r.label] if r.ok else r.message for r in reponses],
                "confiance": [r.score for r in reponses]}))
            st.write(client.resumer(reponses))
