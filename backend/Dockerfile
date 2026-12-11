# Build context is the repository root (see docker-compose.yml), so this
# image can copy both backend/ and its sibling data/ and scripts/
# directories, matching the relative layout app/config.py expects.
FROM python:3.11-slim

WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/ backend/
COPY data/ data/
COPY scripts/ scripts/

RUN chmod +x backend/entrypoint.sh \
    && mkdir -p backend/data backend/app/ml/artifacts \
    && useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app

WORKDIR /app/backend

EXPOSE 8020

USER 10001:10001

ENTRYPOINT ["./entrypoint.sh"]
