"""Assistant RAG : réponse citée ou abstention."""
import httpx
import pandas as pd
import streamlit as st

from dashboard import commun

st.title("Assistant RAG")
st.caption("L'assistant ne répond qu'aux questions traitées par les documents du cours (TP6, TP7, "
           "semaines 9 et 11). Pour le reste, y compris « bonjour », il s'abstient.")
question = st.text_input("Question sur le cours", placeholder="Pourquoi découper les documents avec un recouvrement ?")
if st.button("Interroger"):
    if len(question.strip()) < 3:
        st.warning("La question doit contenir au moins 3 caractères.")
        st.stop()
    try:
        with st.spinner("Recherche et génération (jusqu'à une minute)..."):
            reponse = httpx.post(f"{commun.adresse('RAG_API_URL')}/v1/rag/ask",
                                 json={"question": question}, timeout=300)
            reponse.raise_for_status()
            r = reponse.json()
    except httpx.HTTPStatusError as e:
        st.error(f"L'API a répondu {e.response.status_code}.")
        st.stop()
    except httpx.HTTPError:
        st.error("API injoignable.")
        st.code("uvicorn api.main:app --port 8000", language="powershell")
        st.stop()

    abstention = r["answer"]["hors_corpus"]
    (st.warning if abstention else st.success)(r["answer"]["reponse"])
    a, b, c, d = st.columns(4)
    a.metric("Abstention", "oui" if abstention else "non")
    b.metric("Modèle appelé", "oui" if r["llm_appele"] else "non (seuil)")
    c.metric("Citations rejetées", r["citations_rejetees"])
    d.metric("Latence", f"{r['latence_s']} s")
    for citation in r["answer"]["citations"]:
        st.markdown(f"**{citation['source']}**, section « {citation['section']} »")
        st.code(citation["extrait"], language=None)
    st.subheader("Passages retrouvés")
    st.dataframe(pd.DataFrame(r["sources"]))
