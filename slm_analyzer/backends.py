"""Model backends. All expose the same `chat()` call so the analyzer and benchmark don't care
which engine is underneath.

- LlamaCppBackend : runs a GGUF file in-process with llama-cpp-python (CPU, fully offline).
- OllamaBackend   : talks to a local Ollama server (easy on Windows/macOS laptops, also offline).
- OpenAICompatBackend : any OpenAI-style /chat/completions API: OpenAI (GPT-4o mini baseline),
                    Gemini's OpenAI-compatible endpoint, llama-server, LM Studio, vLLM ...
- ReplayBackend   : returns pre-recorded outputs (e.g. baseline results supplied by Scivalon),
                    so they can be scored by the same benchmark without re-running anything.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ChatResult:
    text: str
    prompt_tokens: int
    completion_tokens: int
    latency_s: float
    raw: dict = field(default_factory=dict)


class Backend:
    name: str = "backend"
    is_local: bool = True

    def chat(self, messages: list[dict], *, schema: dict | None, temperature: float, seed: int,
             max_tokens: int) -> ChatResult:  # pragma: no cover - interface
        raise NotImplementedError


class LlamaCppBackend(Backend):
    def __init__(self, model_path: str, name: str | None = None, n_ctx: int = 8192,
                 n_threads: int | None = None, chat_format: str | None = None):
        from llama_cpp import Llama  # imported lazily so other backends work without it

        self.name = name or Path(model_path).stem
        self.model_path = model_path
        self.n_ctx = n_ctx
        self._grammar = None
        self.llm = Llama(model_path=model_path, n_ctx=n_ctx, n_threads=n_threads or os.cpu_count(),
                         n_batch=512, chat_format=chat_format, verbose=False)

    def count_tokens(self, text: str) -> int:
        return len(self.llm.tokenize(text.encode("utf-8"), add_bos=False))

    def chat(self, messages, *, schema, temperature, seed, max_tokens):
        kwargs = {}
        if schema is not None:
            # Grammar-constrained decoding: tokens that would break the format are masked out during
            # sampling, so the output always parses. The review schema uses a hand-written GBNF grammar
            # (see schema.py); any other schema goes through llama-cpp-python's converter.
            from .schema import JSON_SCHEMA, REVIEW_GBNF, strip_limits
            if schema is JSON_SCHEMA:
                if self._grammar is None:
                    from llama_cpp import LlamaGrammar
                    self._grammar = LlamaGrammar.from_string(REVIEW_GBNF, verbose=False)
                kwargs["grammar"] = self._grammar
            else:
                kwargs["response_format"] = {"type": "json_object", "schema": strip_limits(schema)}
        if temperature <= 0:
            # Deterministic mode: clear the reused prompt cache so every call evaluates the full prompt from a
            # clean state. Then the same input gives the same output no matter what was analysed before.
            self.llm.reset()
        t0 = time.perf_counter()
        r = self.llm.create_chat_completion(messages=messages, temperature=temperature, seed=seed,
                                            max_tokens=max_tokens, **kwargs)
        dt = time.perf_counter() - t0
        u = r.get("usage", {})
        return ChatResult(r["choices"][0]["message"]["content"] or "", u.get("prompt_tokens", 0),
                          u.get("completion_tokens", 0), dt, {"finish_reason": r["choices"][0].get("finish_reason")})


class OllamaBackend(Backend):
    def __init__(self, model: str, host: str | None = None, num_ctx: int = 8192,
                 name: str | None = None, think: bool | None = None):
        import httpx

        # SLM_OLLAMA_URL points at an Ollama server elsewhere (e.g. a separate Railway service)
        host = host or os.environ.get("SLM_OLLAMA_URL", "http://localhost:11434")
        self.model, self.host, self.num_ctx, self.think = model, host.rstrip("/"), num_ctx, think
        self.name = name or f"ollama:{model}"
        self.client = httpx.Client(timeout=1800)

    def chat(self, messages, *, schema, temperature, seed, max_tokens):
        body = {"model": self.model, "messages": messages, "stream": False,
                "options": {"temperature": temperature, "seed": seed, "num_ctx": self.num_ctx,
                            "num_predict": max_tokens}}
        if self.think is not None:
            body["think"] = self.think  # Qwen3 hybrid models: false = answer directly, no hidden reasoning trace
        if schema is not None:
            # Ollama >= 0.5 supports JSON-schema constrained output. Length limits are removed (same as for the
            # OpenAI strict mode) because long maxLength values make grammar conversion slow or fail; max_tokens
            # and the truncation retry still bound the output.
            from .schema import strip_limits
            body["format"] = strip_limits(schema)
        t0 = time.perf_counter()
        r = self.client.post(f"{self.host}/api/chat", json=body)
        r.raise_for_status()
        dt = time.perf_counter() - t0
        d = r.json()
        return ChatResult(d["message"]["content"], d.get("prompt_eval_count", 0), d.get("eval_count", 0), dt,
                          {"finish_reason": d.get("done_reason")})


class OpenAICompatBackend(Backend):
    is_local = False

    def __init__(self, model: str, base_url: str = "https://api.openai.com/v1", api_key_env: str = "OPENAI_API_KEY",
                 name: str | None = None, strict_schema: bool = True):
        import httpx

        key = os.environ.get(api_key_env)
        if not key:
            raise RuntimeError(f"Environment variable {api_key_env} is not set; cannot call {base_url}.")
        self.model, self.base_url, self.strict = model, base_url.rstrip("/"), strict_schema
        self.name = name or model
        self.client = httpx.Client(timeout=300, headers={"Authorization": f"Bearer {key}"})

    def chat(self, messages, *, schema, temperature, seed, max_tokens):
        body = {"model": self.model, "messages": messages, "temperature": temperature, "seed": seed,
                "max_tokens": max_tokens}
        if schema is not None:
            from .schema import strip_limits
            schema = strip_limits(schema)
            body["response_format"] = {"type": "json_schema",
                                       "json_schema": {"name": "section_review", "strict": self.strict,
                                                       "schema": schema}}
        t0 = time.perf_counter()
        for attempt in range(4):
            r = self.client.post(f"{self.base_url}/chat/completions", json=body)
            if r.status_code == 429 and "insufficient_quota" in r.text:
                # No credits left: retrying cannot help, so fail at once with the API's own message.
                raise RuntimeError(f"API quota exhausted: {r.json().get('error', {}).get('message', r.text)[:300]}")
            if r.status_code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(2 ** attempt * 3)
                continue
            r.raise_for_status()
            break
        dt = time.perf_counter() - t0
        d = r.json()
        u = d.get("usage", {})
        return ChatResult(d["choices"][0]["message"]["content"] or "", u.get("prompt_tokens", 0),
                          u.get("completion_tokens", 0), dt, {"model": d.get("model")})


class ReplayBackend(Backend):
    """Serves recorded outputs from a JSONL file with fields: section_id, run, output (dict or str),
    and optionally prompt_tokens, completion_tokens, latency_s."""

    is_local = False

    def __init__(self, path: str, name: str = "replay"):
        self.name = name
        self.records: dict[tuple[str, int], dict] = {}
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                self.records[(rec["section_id"], int(rec.get("run", 0)))] = rec

    def get(self, section_id: str, run: int) -> ChatResult | None:
        rec = self.records.get((section_id, run)) or self.records.get((section_id, 0))
        if rec is None:
            return None
        out = rec["output"]
        text = out if isinstance(out, str) else json.dumps(out)
        return ChatResult(text, rec.get("prompt_tokens", 0), rec.get("completion_tokens", 0),
                          rec.get("latency_s", 0.0), {})

    def chat(self, messages, **kw):
        raise RuntimeError("ReplayBackend has no live model; use get(section_id, run).")


def build_backend(cfg: dict) -> Backend:
    kind = cfg["backend"]
    args = {k: v for k, v in cfg.items() if k not in ("backend", "price", "params_b", "note")}
    if kind == "llama_cpp":
        return LlamaCppBackend(**args)
    if kind == "ollama":
        return OllamaBackend(**args)
    if kind == "openai":
        return OpenAICompatBackend(**args)
    if kind == "replay":
        return ReplayBackend(**args)
    raise ValueError(f"unknown backend {kind}")
