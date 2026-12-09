# Backend image (e.g. Railway): FastAPI service + llama.cpp + the Qwen3-4B GGUF, CPU only.
# Why Docker: the image contains Python, every library and the model file, so the service runs the same way on any
# server, with no manual setup. Build it with:  docker build -t slm-analyzer .
#
# Start from a small official Python image ("slim" leaves out tools we do not need, so the image is smaller).
FROM python:3.12-slim
WORKDIR /app
# PIP_NO_CACHE_DIR: do not keep pip's download cache (smaller image). PYTHONUNBUFFERED: show log lines immediately.
# HF_HUB_DISABLE_XET: use the plain Hugging Face download method, which proved more reliable on build servers.
ENV PIP_NO_CACHE_DIR=1 PYTHONUNBUFFERED=1 HF_HUB_DISABLE_XET=1
# Compiler only as a fallback: pip uses a prebuilt CPU wheel from the extra index when one matches, otherwise
# it compiles llama.cpp (5-10 minutes on the build machine).
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake && rm -rf /var/lib/apt/lists/*
RUN pip install "llama-cpp-python>=0.3.8" --prefer-binary --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
# Install the libraries BEFORE copying the code: Docker reuses this step from its cache when only the code changes,
# so rebuilding after a code edit takes seconds instead of minutes.
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
# Bake the model into the image (2.5 GB) so cold starts don't download it. MODEL=qwen3-1.7b for a smaller image.
ARG MODEL=qwen3-4b
RUN python scripts/download_models.py ${MODEL}
ENV SLM_MODEL=${MODEL} SLM_CACHE=/app/cache
# Start the web service. 0.0.0.0 = accept connections from outside the container. ${PORT:-8000} = use the port the
# hosting platform gives (Railway sets PORT), or 8000 when none is given.
CMD ["sh", "-c", "uvicorn slm_analyzer.service:app --host 0.0.0.0 --port ${PORT:-8000}"]
