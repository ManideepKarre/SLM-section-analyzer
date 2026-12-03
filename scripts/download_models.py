"""Download the GGUF model files used in the benchmark into ./models (about 15 GB for all six).
  python scripts/download_models.py               # all
  python scripts/download_models.py qwen3-4b      # just one"""
import sys
from pathlib import Path

from huggingface_hub import hf_hub_download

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
for key in sys.argv[1:] or MODELS:
    repo, fname = MODELS[key]
    print("downloading", key, "->", hf_hub_download(repo, fname, local_dir=dest))
