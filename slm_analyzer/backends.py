"""Model backends: the "plugs" that connect the analyzer to a model engine.

WHAT A BACKEND IS
    The analyzer does not care which program actually runs the model. It only calls `backend.chat(...)` and
    gets text back. Each class below implements that same `chat()` call for a different engine:

- LlamaCppBackend : runs a GGUF file in-process with llama-cpp-python (CPU, fully offline).
- OllamaBackend   : talks to a local Ollama server (easy on Windows/macOS laptops, also offline).
- OpenAICompatBackend : any OpenAI-style /chat/completions API: OpenAI (GPT-4o mini baseline),
                    Gemini's OpenAI-compatible endpoint, llama-server, LM Studio, vLLM ...
- ReplayBackend   : returns pre-recorded outputs (e.g. baseline results supplied by Scivalon),
                    so they can be scored by the same benchmark without re-running anything.

WHY SEVERAL BACKENDS
    - llama.cpp is what the benchmark used: one file, no server, exact control over decoding, so results are
      repeatable. But on Windows it can need a C++ compiler to install.
    - Ollama runs the same model files with a one-click installer, so a tester can run the demo without compiling.
    - The OpenAI-style backend is needed for the GPT-4o mini baseline we compare against.
    - Replay lets us score answers that were produced elsewhere, with exactly the same scoring code.
    Because all of them share one interface, the analyzer and the benchmark work the same with each of them,
    which keeps the comparison fair.
"""
from __future__ import annotations

import json
import os
import time  # measuring how long each call takes (latency is one of the benchmark numbers)
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ChatResult:
    """What every backend returns, whatever engine is underneath.

    text              : the model's answer (should be the review JSON)
    prompt_tokens     : how many tokens we sent (input); used for cost and speed numbers
    completion_tokens : how many tokens the model wrote (output)
    latency_s         : how many seconds the call took
    raw               : engine-specific extras, for example finish_reason="length" when the answer was cut off
    """
    text: str
    prompt_tokens: int
    completion_tokens: int
    latency_s: float
    raw: dict = field(default_factory=dict)


class Backend:
    """The common interface. Every backend has a `name` and a `chat()` method.

    is_local=True means the model runs on this computer (no data leaves it, no per-call fee). The benchmark uses
    this to count cost differently for local models and paid APIs.
    """
    name: str = "backend"
    is_local: bool = True

    def chat(self, messages: list[dict], *, schema: dict | None, temperature: float, seed: int,
             max_tokens: int) -> ChatResult:  # pragma: no cover - interface
        raise NotImplementedError


class LlamaCppBackend(Backend):
    """Runs a GGUF model file directly inside this Python process with llama-cpp-python.

    Why this is the main backend: it works fully offline on a normal CPU, needs no separate server, and lets us
    use a grammar so the model can only write valid review JSON (see chat()). That made it the most reliable
    and most repeatable option in the benchmark.
    """

    def __init__(self, model_path: str, name: str | None = None, n_ctx: int = 8192,
                 n_threads: int | None = None, chat_format: str | None = None):
        from llama_cpp import Llama  # imported lazily so other backends work without it

        self.name = name or Path(model_path).stem
        self.model_path = model_path
        # n_ctx = the context window: how many tokens (prompt + answer) the model can handle at once.
        # 8192 fits our longest prompt chunk (3000 tokens) plus instructions plus a full answer, and still runs
        # in the memory of a 16 GB laptop. A bigger window would use more memory for no benefit here.
        self.n_ctx = n_ctx
        self._grammar = None  # built on first use, then reused (building it takes a moment)
        # n_threads: use all CPU cores, because the model runs on the processor and more cores = faster.
        # n_batch=512: how many prompt tokens are processed together; 512 is llama.cpp's usual fast setting.
        self.llm = Llama(model_path=model_path, n_ctx=n_ctx, n_threads=n_threads or os.cpu_count(),
                         n_batch=512, chat_format=chat_format, verbose=False)

    def count_tokens(self, text: str) -> int:
        """Exact token count with this model's own tokenizer (used to decide when to split long sections)."""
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
        # finish_reason tells us if the answer stopped naturally ("stop") or was cut off ("length");
        # the analyzer uses it to decide whether to retry with more room.
        return ChatResult(r["choices"][0]["message"]["content"] or "", u.get("prompt_tokens", 0),
                          u.get("completion_tokens", 0), dt, {"finish_reason": r["choices"][0].get("finish_reason")})


class OllamaBackend(Backend):
    """Talks to an Ollama server (normally running on this same computer at localhost:11434).

    Why: Ollama installs with one click on Windows and macOS and needs no compiler, so it is the easiest way
    for someone else (for example a reviewer) to run the demo. It runs the same GGUF models as llama.cpp.
    """

    def __init__(self, model: str, host: str | None = None, num_ctx: int = 8192,
                 name: str | None = None, think: bool | None = None):
        import httpx  # a small HTTP client library, used to send requests to the Ollama server

        # SLM_OLLAMA_URL points at an Ollama server elsewhere (e.g. a separate Railway service)
        host = host or os.environ.get("SLM_OLLAMA_URL", "http://localhost:11434")
        self.model, self.host, self.num_ctx, self.think = model, host.rstrip("/"), num_ctx, think
        self.name = name or f"ollama:{model}"
        # Timeout 1800 s (30 minutes): on a slow laptop a long section can take several minutes, and we would
        # rather wait than give up on a review that is still being written.
        self.client = httpx.Client(timeout=1800)

    def chat(self, messages, *, schema, temperature, seed, max_tokens):
        # num_ctx: Ollama's default context window is small (2048 tokens), which would silently cut our prompt.
        # We set 8192, the same as llama.cpp, so both backends see the full section.
        # num_predict: Ollama's name for the maximum answer length.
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
        # raise_for_status: if Ollama answered with an error (for example 404 = model not pulled), stop here
        # with a clear error instead of trying to read an answer that is not there. The web service turns this
        # into a readable message with the fix.
        r.raise_for_status()
        dt = time.perf_counter() - t0
        d = r.json()
        return ChatResult(d["message"]["content"], d.get("prompt_eval_count", 0), d.get("eval_count", 0), dt,
                          {"finish_reason": d.get("done_reason")})


class OpenAICompatBackend(Backend):
    """Any API that speaks the OpenAI chat format: OpenAI itself (GPT-4o mini), Gemini, LM Studio, vLLM ...

    Why: GPT-4o mini is what Scivalon uses today, so it is the baseline every small model is compared with.
    is_local=False because the text is sent to a cloud service and each call costs money.
    """
    is_local = False

    def __init__(self, model: str, base_url: str = "https://api.openai.com/v1", api_key_env: str = "OPENAI_API_KEY",
                 name: str | None = None, strict_schema: bool = True):
        import httpx

        # The API key is read from an environment variable, never written in the code or config files,
        # so it cannot be committed to GitHub by accident.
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
            # "Structured outputs": the API is told the exact JSON shape, so GPT-4o mini gets the same help as
            # the small models get from their grammar. That keeps the comparison fair.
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
                # Too many requests or a temporary server problem: wait and try again (3 s, 6 s, 12 s).
                # Waiting longer each time ("exponential backoff") is the standard polite way to retry an API.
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
    and optionally prompt_tokens, completion_tokens, latency_s.

    Why: if Scivalon gives us reviews their own system already produced, we can score them with exactly the
    same code as our models, without calling any model again. JSONL = one JSON record per line.
    """

    is_local = False

    def __init__(self, path: str, name: str = "replay"):
        self.name = name
        # Index the records by (section, run) so each lookup is instant.
        self.records: dict[tuple[str, int], dict] = {}
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                self.records[(rec["section_id"], int(rec.get("run", 0)))] = rec

    def get(self, section_id: str, run: int) -> ChatResult | None:
        # If there is no record for this exact run, use run 0 (many baselines were recorded only once).
        rec = self.records.get((section_id, run)) or self.records.get((section_id, 0))
        if rec is None:
            return None
        out = rec["output"]
        text = out if isinstance(out, str) else json.dumps(out)
        return ChatResult(text, rec.get("prompt_tokens", 0), rec.get("completion_tokens", 0),
                          rec.get("latency_s", 0.0), {})

    def chat(self, messages, **kw):
        # A replay has no model behind it, so it cannot answer new questions.
        raise RuntimeError("ReplayBackend has no live model; use get(section_id, run).")


def build_backend(cfg: dict) -> Backend:
    """Create the right backend from one entry of configs/models.yaml.

    The "backend" field picks the class; the other fields are passed to it. Fields that only describe the
    model for people or for the cost calculation (price, params_b, note) are removed first.
    """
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
