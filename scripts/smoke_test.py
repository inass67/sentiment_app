"""Test de réception du TP6, contre la pile lancée par docker compose up -d --wait.

    python scripts/smoke_test.py
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[1]
load_dotenv(RACINE / ".env")
API = f"http://localhost:{os.getenv('API_PORT', '8000')}"
UI = f"http://localhost:{os.getenv('UI_PORT', '8501')}"
CLE = {"X-API-Key": os.getenv("API_KEY", "")}


def docker(*args: str) -> str:
    r = subprocess.run(["docker", *args], cwd=RACINE, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:200])
    return r.stdout.strip()


def inspecter(service: str) -> dict:
    return json.loads(docker("inspect", docker("compose", "ps", "-q", service)))[0]


def predire(texte: str, entetes: dict) -> httpx.Response:
    return httpx.post(f"{API}/v1/predict", json={"text": texte}, headers=entetes, timeout=10)


def sante() -> bool:
    return httpx.get(f"{API}/health", timeout=10).status_code == 200


def prediction() -> bool:
    r = predire("Produit excellent, je recommande vivement", CLE)
    return r.status_code == 200 and r.json()["label"] == "POSITIVE"


def sans_cle() -> bool:
    return predire("Bon produit", {}).status_code == 401


def texte_vide() -> bool:
    return predire("", CLE).status_code == 422


def interface() -> bool:
    return httpx.get(f"{UI}/_stcore/health", timeout=10).status_code == 200


def etats_healthy() -> bool:
    return all(inspecter(s)["State"]["Health"]["Status"] == "healthy" for s in ("api", "ui"))


def ordre() -> bool:
    return inspecter("ui")["State"]["StartedAt"] > inspecter("api")["State"]["StartedAt"]


def non_root() -> bool:
    return docker("compose", "exec", "-T", "api", "id", "-u") != "0"


def image_propre() -> bool:
    # on inspecte l'image, sans le volume qui apporte le modèle
    fichiers = docker("run", "--rm", "--entrypoint", "ls", "sentiment-api:tp6", "-A", "/app").split()
    return "api" in fichiers and not {".env", ".venv", ".git", "models"} & set(fichiers)


TESTS = [("API : /health répond 200", sante), ("API : avis positif reconnu", prediction),
         ("API : 401 sans clé", sans_cle), ("API : 422 sur un texte vide", texte_vide),
         ("UI : répond 200", interface), ("api et ui sont healthy", etats_healthy),
         ("ui démarre après api", ordre), ("utilisateur non root", non_root),
         ("image sans .env, .venv, .git ni modèle", image_propre)]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    reussis = 0
    for nom, test in TESTS:
        detail = ""
        try:
            ok = test()
        except Exception as e:  # noqa: BLE001  une panne est un échec, pas un arrêt
            ok, detail = False, f" : {type(e).__name__} {e}"
        reussis += ok
        print(f"  [{'OK   ' if ok else 'ÉCHEC'}] {nom}{detail}")
    print(f"\nRésultat : {reussis}/{len(TESTS)}")
    return 0 if reussis == len(TESTS) else 1


if __name__ == "__main__":
    sys.exit(main())
