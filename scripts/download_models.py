"""Download the GGUF model files used in the benchmark into ./models (about 15 GB for all six).
  python scripts/download_models.py               # all
  python scripts/download_models.py qwen3-4b      # just one

Why GGUF files: GGUF is the model file format that llama.cpp (and Ollama) run on a normal CPU.
Why "Q4_K_M": the models are "quantised" to about 4 bits per number instead of 16. That makes them about 4 times
smaller (2-3 GB instead of 8 GB) and much faster on a CPU, with only a small loss in quality. Q4_K_M is the
commonly recommended balance between size and quality.
The files come from Hugging Face, the standard public site for model files. The model files are not stored in
this Git repository because they are far too large."""
import sys
from pathlib import Path

from huggingface_hub import hf_hub_download

# key in configs/models.yaml -> (Hugging Face repository, file name). The six models compared in the benchmark.
MODELS = {
    "qwen3-4b": ("unsloth/Qwen3-4B-Instruct-2507-GGUF", "Qwen3-4B-Instruct-2507-Q4_K_M.gguf"),
    "phi4-mini": ("unsloth/Phi-4-mini-instruct-GGUF", "Phi-4-mini-instruct-Q4_K_M.gguf"),
    "gemma3-4b": ("ggml-org/gemma-3-4b-it-GGUF", "gemma-3-4b-it-Q4_K_M.gguf"),
    "llama3.2-3b": ("bartowski/Llama-3.2-3B-Instruct-GGUF", "Llama-3.2-3B-Instruct-Q4_K_M.gguf"),
    "qwen3-1.7b": ("unsloth/Qwen3-1.7B-GGUF", "Qwen3-1.7B-Q4_K_M.gguf"),
    "qwen2.5-7b": ("bartowski/Qwen2.5-7B-Instruct-GGUF", "Qwen2.5-7B-Instruct-Q4_K_M.gguf"),
}
dest = Path(__file__).resolve().parent.parent / "models"
dest.mkdir(exist_ok=True)
# Download the models named on the command line, or all of them if none are named.
for key in sys.argv[1:] or MODELS:
    repo, fname = MODELS[key]
    print("downloading", key, "->", hf_hub_download(repo, fname, local_dir=dest))
