FROM python:3.11-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt pyproject.toml ./
COPY src ./src
COPY knowledge ./knowledge
COPY scripts ./scripts

RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -e .

# models/ is not stored in Git, so train the time predictor while the image is built.
RUN mkdir -p data/generated models reports \
    && python -c "from opspilot.data_gen.orders import generate_history, write_history_csv; write_history_csv(generate_history(6000, 5042), 'data/generated/history.csv')" \
    && python -m opspilot.prediction.train --history data/generated/history.csv --out models \
    && rm -rf data

RUN useradd --create-home appuser \
    && mkdir -p uploads models reports \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000
# Render sets PORT (default 10000). Locally and in docker compose it falls back to 8000.
CMD ["sh", "-c", "uvicorn opspilot.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
