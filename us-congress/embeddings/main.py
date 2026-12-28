from typing import Annotated

from fastapi import FastAPI, HTTPException, Path
from psycopg import Error as PsycopgError
# from opentelemetry.sdk.trace import TracerProvider
# from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

from bill_embeddings import BillEmbeddingCreator, BillNotFoundError
from database import EmbeddingsDatabase
from schemas.embed_req import EmbedQueryRequest
from schemas.embed_res import EmbeddingResponse
from schemas.rerank_req import RerankCandidate, RerankRequest
from vectors import (
    EMBEDDING_DIMENSIONS,
    EMBEDDING_MODEL,
    create_default_text_embedder,
)
from reranker import Reranker
# provider = TracerProvider()
# provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

app = FastAPI()
text_embedder = create_default_text_embedder()
bill_embedding_creator = BillEmbeddingCreator(text_embedder)


@app.get("/health")
def health() -> dict[str, str]:
    """Report healthy only when PostgreSQL accepts a connection."""
    try:
        with EmbeddingsDatabase() as database:
            database.check_connection()
    except PsycopgError as error:
        raise HTTPException(
            status_code=503,
            detail="database unavailable",
        ) from error
    return {"status": "ok"}


@app.post("/embeddings")
def embed_query(req: EmbedQueryRequest) -> EmbeddingResponse:
    """Generate and return a vector embedding for a given text."""
    vector = text_embedder.embed_text(req.input)
    return {
        "model": EMBEDDING_MODEL,
        "dimensions": EMBEDDING_DIMENSIONS,
        "embedding": vector,
    }


@app.post("/generate")
def generate_missing_embeddings() -> dict[str, int | bool]:
    """Run one bounded batch of missing bill embeddings."""
    return bill_embedding_creator.create_missing()

@app.post("/reranked", response_model=list[RerankCandidate])
def rerank_candidates(req: RerankRequest) -> list[RerankCandidate]:
    ranked = Reranker.rank(req.searchQuery, req.candidates)
    return [
        candidate.model_copy(update={"relevance": float(score)})
        for candidate, score in ranked
    ]
@app.put("/embeddings/{bill_id}")
def set_embeddings(
    bill_id: Annotated[
        str,
        Path(title="The id of the bill for which to create embeddings"),
    ],
):
    """Create and persist a bill's embedding chunks only when none exist."""
    try:
        return bill_embedding_creator.create(bill_id)
    except BillNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
