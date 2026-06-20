FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        curl \
        git \
        make \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY pipelines ./pipelines
COPY dbt ./dbt
COPY scripts ./scripts
COPY tests ./tests

RUN pip install --upgrade pip \
    && pip install ".[dev]" \
    && cp dbt/profiles.yml.example dbt/profiles.yml

COPY .env.example .env

RUN mkdir -p data credentials

CMD ["sleep", "infinity"]
