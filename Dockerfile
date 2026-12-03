# Backend image (e.g. Railway): FastAPI service + llama.cpp + the Qwen3-4B GGUF, CPU only.
FROM python:3.12-slim
WORKDIR /app
ENV PIP_NO_CACHE_DIR=1 PYTHONUNBUFFERED=1 HF_HUB_DISABLE_XET=1
# Compiler only as a fallback: pip uses a prebuilt CPU wheel from the extra index when one matches, otherwise
# it compiles llama.cpp (5-10 minutes on the build machine).
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake && rm -rf /var/lib/apt/lists/*
RUN pip install "llama-cpp-python>=0.3.8" --prefer-binary --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
# Bake the model into the image (2.5 GB) so cold starts don't download it. MODEL=qwen3-1.7b for a smaller image.
ARG MODEL=qwen3-4b
RUN python scripts/download_models.py ${MODEL}
ENV SLM_MODEL=${MODEL} SLM_CACHE=/app/cache
CMD ["sh", "-c", "uvicorn slm_analyzer.service:app --host 0.0.0.0 --port ${PORT:-8000}"]
