from collections.abc import Callable, Mapping

from bill_content import bill_chunks
from database import EmbeddingsDatabase
from vectors import EMBEDDING_BATCH_SIZE, TextEmbeddingGenerator

BILL_BATCH_SIZE = 50


class BillNotFoundError(LookupError):
    """Raised when an embedding is requested for a bill absent from the database."""


class BillEmbeddingCreator:
    """Create bill embeddings by composing a text embedder, formatter, and database."""

    def __init__(
        self,
        text_embedder: TextEmbeddingGenerator,
        database_factory: Callable[[], EmbeddingsDatabase] = EmbeddingsDatabase,
        bill_formatter: Callable[[Mapping[str, object]], list[str]] = bill_chunks,
    ):
        """Inject the shared text embedder and bill-specific dependencies."""
        self._text_embedder = text_embedder
        self._database_factory = database_factory
        self._bill_formatter = bill_formatter

    def create(self, bill_id: str) -> dict[str, int | bool | str]:
        """Persist a bill's formatted chunks unless embeddings already exist."""
        with self._database_factory() as database:
            if not database.lock_bill(bill_id):
                raise BillNotFoundError(f"Bill {bill_id} was not found")
            if database.has_embeddings(bill_id):
                return {"bill_id": bill_id, "created": False, "chunks": 0}

            bill = database.get_bill(bill_id)
            if bill is None:
                raise BillNotFoundError(f"Bill {bill_id} was not found")

            chunks = self._bill_formatter(bill)
            vectors = self._embed_chunks(chunks)
            for chunk_number, (content, vector) in enumerate(zip(chunks, vectors)):
                database.insert_embedding(bill_id, chunk_number, content, vector)

        return {"bill_id": bill_id, "created": True, "chunks": len(chunks)}

    def create_missing(
        self,
        max_bills: int = BILL_BATCH_SIZE,
    ) -> dict[str, int | bool]:
        """Generate one bounded batch of missing bill embeddings under a lock."""
        if max_bills < 1:
            raise ValueError("max_bills must be positive")

        processed = 0
        with self._database_factory() as database:
            if not database.try_advisory_lock():
                return {"processed": 0, "skipped": True}

            try:
                bill_ids = database.missing_bill_ids(max_bills)
                for bill_id in bill_ids:
                    result = self.create(bill_id)
                    processed += int(result["created"])
            finally:
                database.release_advisory_lock()

        return {
            "processed": processed,
            "skipped": False,
            "batch_limit_reached": len(bill_ids) == max_bills,
        }

    def _embed_chunks(self, chunks: list[str]) -> list[list[float]]:
        """Embed bill chunks in bounded batches through the shared text generator."""
        vectors = []
        for offset in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
            vectors.extend(
                self._text_embedder.embed_texts(
                    chunks[offset : offset + EMBEDDING_BATCH_SIZE]
                )
            )
        return vectors
