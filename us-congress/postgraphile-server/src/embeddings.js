const embeddingsUrl = process.env.EMBEDDINGS_URL ?? 'http://embeddings:4100';
const RERANK_TIMEOUT_MS = 60_000;

class Embeddings {
  static _isValidEmbedding(embedding, dimensions) {
    return (
      Array.isArray(embedding) &&
      embedding.length === dimensions &&
      Number.isInteger(dimensions) &&
      embedding.every((value) => Number.isFinite(value))
    );
  }
  async getQueryEmbedding(searchQuery) {
    const embeddingResponse = await fetch(`${embeddingsUrl}/embeddings`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ input: searchQuery }),
      signal: AbortSignal.timeout(10_000),
    });

    if (!embeddingResponse.ok) {
      throw new Error(
        `Query embedding service failed with HTTP ${embeddingResponse.status}`
      );
    }
    const { embedding, dimensions } = await embeddingResponse.json();
    if (!Embeddings._isValidEmbedding(embedding, dimensions)) {
      throw new Error('Query embedding service returned an invalid vector');
    }
    return embedding;
  }
  async getRerankedResults(searchQuery, candidates) {
    const rerankResponse = await fetch(`${embeddingsUrl}/reranked`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ searchQuery, candidates }),
      signal: AbortSignal.timeout(RERANK_TIMEOUT_MS),
    });

    if (!rerankResponse.ok) {
      throw new Error(
        `Candidate reranking service failed with HTTP ${rerankResponse.status}`
      );
    }

    const results = await rerankResponse.json();
    if (!Array.isArray(results)) {
      throw new Error(
        'Candidate reranking service returned an invalid response'
      );
    }
    return results;
  }
}

export default Embeddings;
