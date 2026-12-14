# Bill embeddings service

The Python/FastAPI service generates FastEmbed vectors for bill content and
semantic-search queries.

## Configuration

- `DATABASE_URL` — PostgreSQL connection string.
- `EMBEDDING_MODEL` — optional FastEmbed model name (default
  `BAAI/bge-small-en-v1.5`).
- `EMBEDDING_DIMENSIONS` — expected vector width (default `384`); must match the
  `embeddings.embedding` column.

## API

- `GET /health` checks database connectivity.
- `POST /embeddings` accepts `{"input":"What bills address health care costs?"}`
  and returns the model name, dimensions, and numeric vector.
- `PUT /embeddings/{bill_id}` creates bill chunks and vectors only if that bill
  has no stored embeddings.

The service is only reachable on the Compose network and listens on port 4100.

## Scheduled generation

At minute 35 of each hour, the cron job calls the local generation endpoint.
One run processes at most 50 bills, in batches of at most 64 text chunks, and
commits each bill atomically. PostgreSQL advisory locking prevents overlapping
runs. Bills with existing embeddings are skipped.

## Local development

From this directory:

```bash
uv sync --frozen --no-dev --no-install-project
uv run --no-sync uvicorn main:app --host 0.0.0.0 --port 4100
uv run --no-sync python -m unittest discover -s tests -v
```

Run the model-ranking benchmark separately (it loads the configured embedding
model and reports semantic-ranking accuracy and average inference time. The
bottom-three accuracy is informational; top-three rankings and hard-negative
checks determine pass/fail:

```bash
uv run --no-sync python -m unittest tests.benchmark.benchmark -v
```
