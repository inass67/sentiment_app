"""La fonction predict() du TP 1, devenue l'interface publique du paquet."""
import os
from functools import lru_cache
from importlib.resources import files
from typing import TypedDict

import joblib


class Resultat(TypedDict):
    label: str
    score: float


@lru_cache(maxsize=1)
def charger_modele():
    """MODEL_PATH (si defini) prime ; sinon le modele est lu dans le paquet installe."""
    chemin = os.getenv("MODEL_PATH")
    if chemin:
        return joblib.load(chemin)
    with files("sentiment_app").joinpath("modele/sentiment.joblib").open("rb") as f:
        return joblib.load(f)


def predict(texte: str) -> Resultat:
    if not isinstance(texte, str) or not texte.strip():
        raise ValueError("texte vide")
    modele = charger_modele()
    return {"label": str(modele.predict([texte])[0]),
            "score": round(float(modele.predict_proba([texte]).max()), 4)}
