"""HTTP service.  Run:  uvicorn slm_analyzer.service:app --port 8000
Choose the model with env var SLM_MODEL (a key in configs/models.yaml)."""
from __future__ import annotations

import os
import threading

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .analyzer import SectionAnalyzer
from .backends import build_backend
from .config import load_models

app = FastAPI(title="SLM Section Analyzer", version="0.1.0")
_lock = threading.Lock()  # llama.cpp model objects are not thread-safe: one request at a time
_state: dict = {}


def _analyzer() -> SectionAnalyzer:
    if "an" not in _state:
        cfg = load_models()
        key = os.environ.get("SLM_MODEL", cfg.get("default_model"))
        _state["an"] = SectionAnalyzer(build_backend(cfg["models"][key]), repair_quotes=True)
        _state["model_key"] = key
    return _state["an"]


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=50, description="The section text")
    title: str = "Unknown"
    section_name: str = "Unknown"
    seed: int = 0


@app.get("/health")
def health():
    return {"status": "ok", "model": _state.get("model_key")}


@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    with _lock:
        out = _analyzer().analyze(req.text, title=req.title, section_name=req.section_name, seed=req.seed)
    if not out["ok"]:
        raise HTTPException(status_code=502, detail={"error": "model returned no valid review", "meta": out["meta"]})
    for a in out["meta"]["attempts"]:
        a.pop("raw_output", None)
    return out


@app.get("/", response_class=HTMLResponse)
def demo_page():
    return """<!doctype html><html><head><meta charset=utf-8><title>SLM Section Analyzer</title>
<style>body{font-family:system-ui;max-width:900px;margin:2em auto;padding:0 1em}textarea{width:100%;height:260px}
pre{background:#f4f4f4;padding:1em;white-space:pre-wrap}.ok{color:#137333}.bad{color:#b3261e}</style></head><body>
<h2>SLM research-paper section analyzer</h2>
<p><input id=title placeholder="Paper title" size=50> <input id=sec placeholder="Section name (e.g. Methods)"></p>
<textarea id=text placeholder="Paste one section of a paper here"></textarea>
<p><button onclick=go()>Analyze</button> <span id=status></span></p><div id=out></div>
<script>
async function go(){const s=document.getElementById('status');s.textContent='Running on CPU, this can take 1-3 minutes...';
const r=await fetch('/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
text:document.getElementById('text').value,title:document.getElementById('title').value||'Unknown',
section_name:document.getElementById('sec').value||'Unknown'})});const d=await r.json();
if(!r.ok){s.textContent='Failed';document.getElementById('out').innerHTML='<pre>'+JSON.stringify(d,null,2)+'</pre>';return}
const qc=d.quote_check_after_repair||d.quote_check;const det={};(qc.details||[]).forEach(x=>det[x.where]=x.status);
const esc=t=>t.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const q=(w,t)=>`<blockquote class=${['exact','elided'].includes(det[w])?'ok':'bad'}>"${esc(t)}" <small>[${det[w]}]</small></blockquote>`;
let h=`<h3>Summary</h3><p>${esc(d.review.summary)}</p><h3>Strengths</h3>`;
d.review.strengths.forEach((x,i)=>h+=`<p><b>${esc(x.point)}</b></p>`+q('strengths['+i+']',x.quote));
h+='<h3>Issues</h3>';d.review.issues.forEach((x,i)=>h+=`<p><b>[${x.severity}] ${esc(x.point)}</b><br>Fix: ${esc(x.suggestion)}</p>`+q('issues['+i+']',x.quote));
h+='<h3>Suggested improvements</h3><ol>'+d.review.suggested_improvements.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ol>';
h+=`<p><small>${d.meta.model} | ${d.meta.latency_s}s | ${d.meta.prompt_tokens}+${d.meta.completion_tokens} tokens | quotes verified: ${qc.counts.exact}/${qc.total}</small></p>`;
document.getElementById('out').innerHTML=h;s.textContent='Done';}
</script></body></html>"""
