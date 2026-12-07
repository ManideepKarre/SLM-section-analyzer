"""The service must explain setup failures (missing engine, model file, Ollama) instead of a bare 500."""
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from slm_analyzer import service  # noqa: E402

TEXT = "We measured each sample three times at room temperature with a calibrated balance and report the mean. " * 2


@pytest.fixture
def client(monkeypatch):
    service._state.clear()
    monkeypatch.setenv("SLM_CACHE", "off")
    yield TestClient(service.app, raise_server_exceptions=False)
    service._state.clear()


def _broken(exc):
    def build(_cfg):
        raise exc
    return build


@pytest.mark.parametrize("exc, hint", [
    (ModuleNotFoundError("No module named 'llama_cpp'"), "ollama-qwen3-4b"),
    (ValueError("Model path does not exist: models/x.gguf"), "download_models.py"),
])
def test_analyze_returns_503_with_fix(client, monkeypatch, exc, hint):
    monkeypatch.setattr(service, "build_backend", _broken(exc))
    r = client.post("/analyze", json={"text": TEXT})
    assert r.status_code == 503
    d = r.json()["detail"]
    assert d["error"] == "the model is not available"
    assert hint in d["fix"]


def test_unknown_model_key(client, monkeypatch):
    monkeypatch.setenv("SLM_MODEL", "no-such-model")
    r = client.post("/analyze", json={"text": TEXT})
    assert r.status_code == 503
    assert "not a key" in r.json()["detail"]["fix"]


def test_health_reports_the_problem(client, monkeypatch):
    monkeypatch.setattr(service, "build_backend", _broken(ModuleNotFoundError("No module named 'llama_cpp'")))
    d = client.get("/health").json()
    assert d["status"] == "error" and "llama-cpp-python" in d["fix"]
