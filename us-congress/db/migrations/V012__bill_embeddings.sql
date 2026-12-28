CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE embeddings (
  id           BIGSERIAL PRIMARY KEY,
  bill_id      TEXT        NOT NULL REFERENCES bills (bill_id),
  chunk_number INTEGER     NOT NULL,
  content      TEXT        NOT NULL,
  embedding    vector(384) NOT NULL,
  UNIQUE (bill_id, chunk_number)
);

COMMENT ON TABLE embeddings IS E'@omit\nGenerated text chunks and vector embeddings for semantic search; maintained by the embeddings service.';

CREATE FUNCTION search_bill_embeddings(
  query_embedding vector,
  result_limit INTEGER
)
RETURNS TABLE (
  bill_id TEXT,
  title TEXT,
  content TEXT,
  relevance DOUBLE PRECISION
)
LANGUAGE sql
STABLE
AS $$
  WITH best_chunks AS (
    SELECT DISTINCT ON (b.bill_id)
      b.bill_id,
      COALESCE(b.title, b.official_title, b.short_title) AS title,
      e.content,
      (1 - (e.embedding <=> query_embedding))::DOUBLE PRECISION AS relevance
    FROM embeddings e
    JOIN bills b ON b.bill_id = e.bill_id
    ORDER BY b.bill_id, e.embedding <=> query_embedding
  )
  SELECT bill_id, title, content, relevance
  FROM best_chunks
  ORDER BY relevance DESC
  LIMIT LEAST(GREATEST(result_limit, 1), 100)
$$;
