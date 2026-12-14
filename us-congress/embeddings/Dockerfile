FROM python:3.14-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends cron \
    && apt-get clean \
    && pip install --no-cache-dir uv==0.12.23

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .
COPY embeddings_cron /etc/cron.d/embeddings_cron
RUN chmod 0644 /etc/cron.d/embeddings_cron \
    && crontab /etc/cron.d/embeddings_cron

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
EXPOSE 4100

CMD ["/bin/sh", "-c", "printenv > /etc/environment && cron && exec uvicorn main:app --host 0.0.0.0 --port 4100"]
