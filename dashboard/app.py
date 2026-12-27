"""Tableau de bord : python -m streamlit run dashboard/app.py --server.port 8503"""
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))  # pour importer "dashboard" et "ui"

import streamlit as st  # noqa: E402

from dashboard import commun  # noqa: E402

st.set_page_config(page_title="Tableau de bord", layout="wide")
page = st.navigation([
    st.Page(ICI / "vues" / "accueil.py", title="Accueil", default=True),
    st.Page(ICI / "vues" / "sentiment.py", title="Sentiment"),
    st.Page(ICI / "vues" / "rag.py", title="Assistant RAG", url_path="rag"),
])
commun.barre_laterale()
page.run()
