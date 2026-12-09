"""HTTP service.  Run:  uvicorn slm_analyzer.service:app --port 8000

WHAT THIS FILE DOES
    It turns the analyzer into a small web service, so other programs (Scivalon's product, or the demo page in a
    browser) can send a paper section over HTTP and get the review back as JSON. It has four addresses:
      POST /analyze   send a section, get a review
      GET  /health    is the service ready, and is the model really loaded?
      GET  /          the demo web page
      GET  /config.js a tiny settings file the demo page reads (where the API is)

WHY FASTAPI
    FastAPI is a widely used Python web framework. It checks incoming requests automatically (for example that
    the text is at least 50 characters) and produces clear JSON errors, with very little code. uvicorn is the
    server program that runs it.

Deterministic by default: temperature 0 (greedy decoding), seed 0, fixed prompt version, one model file, and a
result cache, so the same section always returns the identical review. Environment variables:
  SLM_MODEL   key in configs/models.yaml (default: default_model)
  SLM_PROMPT  prompt version, v3 or v4 (default v3)
  SLM_RULES   1 = merge the rule-based safety net (default 0)
  SLM_CACHE   directory for cached reviews (default "cache"); set to "off" to disable
  SLM_CORS_ORIGINS  comma-separated frontend origins allowed to call the API (for a separately hosted frontend)
(Environment variables are used instead of code changes so the same code runs on a laptop, in Docker and on a
server, and each place only sets its own values.)"""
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
# (CORS: browsers block a web page from calling an API on a different address unless the API allows it. We only
# allow the addresses given here, and only GET/POST, so random websites cannot use the service.)
if os.environ.get("SLM_CORS_ORIGINS"):
    from fastapi.middleware.cors import CORSMiddleware
    app.add_middleware(CORSMiddleware, allow_origins=os.environ["SLM_CORS_ORIGINS"].split(","),
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
_lock = threading.Lock()  # llama.cpp model objects are not thread-safe: one request at a time
# _state keeps the loaded analyzer between requests. Loading a 2.5 GB model takes seconds, so we load it once
# (on the first request) and reuse it, instead of loading it for every section.
_state: dict = {}
_DEMO_HTML = Path(__file__).parent / "static" / "demo.html"


def _analyzer() -> SectionAnalyzer:
    """Return the shared analyzer, creating it (and loading the model) the first time it is needed.

    Settings used here and why:
      repair_quotes=True : the user sees the paper's exact sentence even when the model changed a character.
      temperature=0.0    : same input -> same review (Scivalon's consistency requirement).
      cache              : identical requests return the identical saved review, instantly.
    If loading fails (missing engine, missing model file ...), the error goes up to the caller, which turns it
    into a readable message with _explain(). Nothing is stored, so the next request tries again.
    """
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
    """What a caller must send to POST /analyze (FastAPI checks this automatically).

    text: at least 50 characters, because shorter input is not a real section and only gives a useless review.
    title / section_name: optional, but they help the model (and the section name picks the v4 checklist).
    seed: kept at 0 normally; it exists so tests can check that the result does not depend on it.
    """
    text: str = Field(min_length=50, description="The section text")
    title: str = "Unknown"
    section_name: str = "Unknown"
    seed: int = 0


def _safe_default_model() -> str | None:
    """The default model name from the config, or None if even the config cannot be read (used in error messages)."""
    try:
        return load_models().get("default_model")
    except Exception:
        return None


def _explain(exc: Exception) -> dict:
    """Turn a setup/runtime failure into a message a tester can act on, instead of a bare 500.

    Why this exists: reviewers testing the service once got only "Internal Server Error" with no reason.
    The real causes are almost always setup problems, so we recognise the common ones and say exactly what to do:
      - llama-cpp-python not installed          -> install it, or use Ollama instead
      - model file not downloaded               -> run the download script
      - SLM_MODEL set to a name that is unknown  -> use a name from configs/models.yaml
      - Ollama not running / model not pulled    -> start it / pull the model
    The original error is always included as "cause", so nothing is hidden.
    """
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
    """'ok' only when the model is loaded and usable; otherwise says why and how to fix it.

    Why it really loads the model: a health check that always says "ok" is misleading. Testers (and servers
    like Railway) open /health first to see whether the service works, so it must reflect the truth.
    """
    try:
        with _lock:
            _analyzer()
    except Exception as exc:
        return {"status": "error", **_explain(exc)}
    return {"status": "ok", "model": _state.get("model_key")}


@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    """Review one section and return {review, ok, quote_check, quote_check_after_repair, meta}.

    Status codes, and what each means:
      200  a review was produced
      422  the request itself was wrong (for example text shorter than 50 characters); FastAPI does this
      502  the model ran but did not produce a valid review, even after the retries
      503  the model is not available (setup problem); the answer says what to fix
    """
    try:
        # The lock makes requests wait in line: llama.cpp cannot run two reviews at once on the same model.
        with _lock:
            out = _analyzer().analyze(req.text, title=req.title, section_name=req.section_name, seed=req.seed)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=_explain(exc)) from exc
    if not out["ok"]:
        raise HTTPException(status_code=502, detail={"error": "model returned no valid review", "meta": out["meta"]})
    # Remove the raw model text of failed attempts: it is long and only useful for debugging, not for the user.
    for a in out["meta"]["attempts"]:
        a.pop("raw_output", None)
    return out


@app.get("/config.js")
def frontend_config():
    # Same-origin deployment: the page calls this service, so no extra configuration is needed.
    # (When the page is hosted elsewhere, e.g. Netlify, frontend/config.js sets the API address instead.)
    from fastapi.responses import Response
    return Response("window.SLM_API_BASE = window.SLM_API_BASE || '';", media_type="application/javascript")


@app.get("/", response_class=HTMLResponse)
def demo_page():
    # The demo is one static, framework-free HTML file (slm_analyzer/static/demo.html); it calls POST /analyze.
    # Framework-free on purpose: no build step and no npm install, so anyone can run or host it as is.
    return _DEMO_HTML.read_text(encoding="utf-8")
