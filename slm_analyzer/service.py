"""HTTP service.  Run:  uvicorn slm_analyzer.service:app --port 8000

Deterministic by default: temperature 0 (greedy decoding), seed 0, fixed prompt version, one model file, and a
result cache, so the same section always returns the identical review. Environment variables:
  SLM_MODEL   key in configs/models.yaml (default: default_model)
  SLM_PROMPT  prompt version, v3 or v4 (default v3)
  SLM_RULES   1 = merge the rule-based safety net (default 0)
  SLM_CACHE   directory for cached reviews (default "cache"); set to "off" to disable
  SLM_CORS_ORIGINS  comma-separated frontend origins allowed to call the API (for a separately hosted frontend)"""
from __future__ import annotations

import os
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .analyzer import SectionAnalyzer
from .backends import build_backend
from .cache import ResultCache
from .config import load_models

app = FastAPI(title="SLM Section Analyzer", version="0.1.0")
# Allow a separately hosted frontend (e.g. Netlify) to call the API: SLM_CORS_ORIGINS="https://my-site.netlify.app"
if os.environ.get("SLM_CORS_ORIGINS"):
    from fastapi.middleware.cors import CORSMiddleware
    app.add_middleware(CORSMiddleware, allow_origins=os.environ["SLM_CORS_ORIGINS"].split(","),
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
_lock = threading.Lock()  # llama.cpp model objects are not thread-safe: one request at a time
_state: dict = {}
_DEMO_HTML = Path(__file__).parent / "static" / "demo.html"


def _analyzer() -> SectionAnalyzer:
    if "an" not in _state:
        cfg = load_models()
        key = os.environ.get("SLM_MODEL", cfg.get("default_model"))
        cache_dir = os.environ.get("SLM_CACHE", "cache")
        _state["an"] = SectionAnalyzer(
            build_backend(cfg["models"][key]), repair_quotes=True, temperature=0.0,
            prompt_version=os.environ.get("SLM_PROMPT", "v3"), rules=os.environ.get("SLM_RULES", "0") == "1",
            cache=None if cache_dir.lower() == "off" else ResultCache(cache_dir))
        _state["model_key"] = key
    return _state["an"]


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=50, description="The section text")
    title: str = "Unknown"
    section_name: str = "Unknown"
    seed: int = 0


def _safe_default_model() -> str | None:
    try:
        return load_models().get("default_model")
    except Exception:
        return None


def _explain(exc: Exception) -> dict:
    """Turn a setup/runtime failure into a message a tester can act on, instead of a bare 500."""
    key = os.environ.get("SLM_MODEL") or _safe_default_model()
    msg, kind = str(exc), type(exc).__name__
    if isinstance(exc, ModuleNotFoundError) and "llama_cpp" in msg:
        fix = (f"Model '{key}' needs llama-cpp-python, which is not installed. Either install it "
               "(pip install llama-cpp-python) and run `python scripts/download_models.py qwen3-4b`, or use Ollama: "
               "`ollama pull qwen3:4b-instruct-2507-q4_K_M` and start the service with SLM_MODEL=ollama-qwen3-4b.")
    elif "does not exist" in msg or isinstance(exc, FileNotFoundError):
        fix = (f"The model file for '{key}' is missing. Run `python scripts/download_models.py {key}`, "
               "or use Ollama with SLM_MODEL=ollama-qwen3-4b.")
    elif isinstance(exc, KeyError):
        fix = f"SLM_MODEL='{key}' is not a key in configs/models.yaml (for example qwen3-4b or ollama-qwen3-4b)."
    elif kind in ("ConnectError", "ConnectTimeout"):
        fix = ("The service could not reach Ollama. Start Ollama (or set SLM_OLLAMA_URL to its address) "
               "and check with `ollama list`.")
    elif kind == "HTTPStatusError" and "404" in msg:
        fix = "Ollama does not have this model. Pull it first: `ollama pull qwen3:4b-instruct-2507-q4_K_M`."
    else:
        fix = "See the service console for the full error."
    return {"error": "the model is not available", "model": key, "cause": f"{kind}: {msg}", "fix": fix}


@app.get("/health")
def health():
    """'ok' only when the model is loaded and usable; otherwise says why and how to fix it."""
    try:
        with _lock:
            _analyzer()
    except Exception as exc:
        return {"status": "error", **_explain(exc)}
    return {"status": "ok", "model": _state.get("model_key")}


@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    try:
        with _lock:
            out = _analyzer().analyze(req.text, title=req.title, section_name=req.section_name, seed=req.seed)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=_explain(exc)) from exc
    if not out["ok"]:
        raise HTTPException(status_code=502, detail={"error": "model returned no valid review", "meta": out["meta"]})
    for a in out["meta"]["attempts"]:
        a.pop("raw_output", None)
    return out


@app.get("/config.js")
def frontend_config():
    # Same-origin deployment: the page calls this service, so no extra configuration is needed.
    from fastapi.responses import Response
    return Response("window.SLM_API_BASE = window.SLM_API_BASE || '';", media_type="application/javascript")


@app.get("/", response_class=HTMLResponse)
def demo_page():
    # The demo is one static, framework-free HTML file (slm_analyzer/static/demo.html); it calls POST /analyze.
    return _DEMO_HTML.read_text(encoding="utf-8")
