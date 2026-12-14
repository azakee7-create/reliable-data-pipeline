FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY scripts/ ./scripts/
COPY tests/ ./tests/

RUN mkdir -p \
    data/raw \
    data/processed \
    data/quarantine \
    logs \
    benchmarks

RUN groupadd --system pipeline && \
    useradd --system --gid pipeline --home-dir /app pipeline && \
    chown -R pipeline:pipeline /app

USER pipeline

ENTRYPOINT ["python", "-m", "src.pipeline"]

CMD ["--help"]
