# Build from the repository root, so the model files are in the build context:
#   docker build -f examples/fastapi-api/Dockerfile -t madrid-price .
#   docker run --rm -p 8000:8000 --name price-api madrid-price
# Optional at run time: -e API_KEY=... (require the X-API-Key header), -e API_DOCS=1 (turn /docs on).

# Pinned by digest so every build starts from the same image; Dependabot proposes updates.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MODELS_DIR=/srv/models \
    API_DOCS=0

# LightGBM needs the OpenMP runtime, which the slim image does not include.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --no-create-home --shell /usr/sbin/nologin --uid 10001 app

WORKDIR /srv
# requirements.txt is a lock file with hashes: pip refuses any package that is not listed or does not match.
COPY examples/fastapi-api/requirements.txt requirements.txt
RUN pip install --require-hashes -r requirements.txt

# Files stay owned by root and read-only for the app user, which only needs to read them.
COPY examples/fastapi-api/app.py examples/fastapi-api/monitor.py ./
COPY models/final-model.pkl models/SHA256SUMS models/prediction-range.json models/app-metadata.json models/

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]
CMD ["uvicorn", "app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-server-header"]
