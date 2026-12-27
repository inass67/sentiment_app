"""Conformité du TP6 : lit les fichiers, ne lance pas Docker (voir scripts/smoke_test.py)."""
import re

import pytest


@pytest.fixture(scope="module")
def dockerfile(root):
    return (root / "Dockerfile").read_text(encoding="utf-8")


def test_construction_en_deux_etapes(dockerfile):
    assert len(re.findall(r"^FROM ", dockerfile, re.M)) == 2 and "COPY --from=" in dockerfile


def test_dependances_installees_avant_le_code(dockerfile):
    assert dockerfile.index("pip install") < dockerfile.index("COPY api/")


def test_utilisateur_non_root_et_healthcheck(dockerfile):
    assert re.search(r"^USER appuser", dockerfile, re.M) and "HEALTHCHECK" in dockerfile


@pytest.mark.parametrize("motif", [".env", ".venv", ".git", "models/"])
def test_dockerignore(root, motif):
    assert motif in (root / ".dockerignore").read_text(encoding="utf-8").splitlines()


def test_compose(root):
    texte = (root / "docker-compose.yml").read_text(encoding="utf-8")
    for attendu in ("service_healthy", "http://api:8000", "profiles: [tracking]", "/app/models:ro"):
        assert attendu in texte


def test_model_path(root, monkeypatch):
    from api.model import load_model
    from predict import charger_modele

    charger_modele.cache_clear()
    monkeypatch.setenv("MODEL_PATH", str(root / "absent.joblib"))
    try:
        with pytest.raises(FileNotFoundError):
            load_model()
    finally:
        charger_modele.cache_clear()
