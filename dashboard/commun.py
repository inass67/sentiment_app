"""Adresses et états des services, partagés par les pages du tableau de bord."""
import os
from dataclasses import dataclass

import httpx
import streamlit as st

from ui import client

ADRESSES = {
    "SENTIMENT_API_URL": ("API sentiment", "http://localhost:8000"),
    "RAG_API_URL": ("API RAG", "http://localhost:8000"),
    "OLLAMA_URL": ("Ollama", "http://localhost:11434"),
    "MLFLOW_URL": ("MLflow", "http://localhost:5000"),
}


@dataclass
class Etat:
    ok: bool
    titre: str
    detail: str = ""
    commande: str = ""


def adresse(nom: str) -> str:
    # l'état de session garde l'adresse quand on change de page
    return st.session_state.get("adresses", {}).get(nom, os.getenv(nom, ADRESSES[nom][1])).rstrip("/")


def barre_laterale() -> None:
    with st.sidebar.expander("Adresses des services"):
        st.session_state["adresses"] = {
            nom: st.text_input(libelle, adresse(nom), key=f"champ_{nom}")
            for nom, (libelle, _) in ADRESSES.items()}


def session_sentiment() -> httpx.Client:
    entetes = {"X-API-Key": client.API_KEY} if client.API_KEY else {}
    return httpx.Client(base_url=adresse("SENTIMENT_API_URL"), timeout=10, headers=entetes)


def lire_json(url: str) -> dict:
    r = httpx.get(url, timeout=5)
    r.raise_for_status()
    return r.json()


def etat_sentiment() -> Etat:
    with session_sentiment() as s:
        r = client.sante(s)
    return Etat(r.ok, "API sentiment", r.message, "uvicorn api.main:app --port 8000")


def etat_rag() -> Etat:
    commande = "uvicorn api.main:app --port 8000"
    try:
        s = lire_json(f"{adresse('RAG_API_URL')}/v1/rag/stats")
    except httpx.HTTPStatusError as e:
        return Etat(False, "API RAG", f"L'API répond {e.response.status_code} : RAG non chargé", commande)
    except (httpx.HTTPError, ValueError):
        return Etat(False, "API RAG", "Injoignable", commande)
    if not s["chunks"]:
        return Etat(False, "API RAG", "Index vide", "python -m rag.ingest")
    return Etat(True, "API RAG", f"{s['chunks']} chunks, modèle {s['modele_llm']}")


def etat_ollama() -> Etat:
    try:
        noms = [m["name"] for m in lire_json(f"{adresse('OLLAMA_URL')}/api/tags").get("models", [])]
    except (httpx.HTTPError, ValueError):
        return Etat(False, "Ollama", "Injoignable", "ollama serve")
    if not noms:
        return Etat(False, "Ollama", "Aucun modèle installé", "ollama pull qwen2.5:3b")
    return Etat(True, "Ollama", ", ".join(noms))


def etat_mlflow() -> Etat:
    commande = "docker compose --profile tracking up -d mlflow"
    try:
        ok = httpx.get(f"{adresse('MLFLOW_URL')}/health", timeout=5).status_code == 200
    except httpx.HTTPError:
        ok = False
    return Etat(ok, "MLflow", "En service" if ok else "Arrêté (facultatif)", commande)
