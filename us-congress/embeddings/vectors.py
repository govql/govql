import math
import os
from collections.abc import Iterable
from typing import Protocol

from fastembed import TextEmbedding

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
EMBEDDING_DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "384"))
EMBEDDING_BATCH_SIZE = 64


class TextEmbeddingModel(Protocol):
    """Describe the model interface consumed by the text embedding generator."""

    def embed(self, documents: Iterable[str]) -> Iterable[Iterable[float]]:
        """Generate one model vector for each document."""
        ...


class TextEmbeddingGenerator:
    """Generate validated vectors through an injected text embedding model."""

    def __init__(
        self,
        model: TextEmbeddingModel,
        model_name: str = EMBEDDING_MODEL,
        dimensions: int = EMBEDDING_DIMENSIONS,
    ):
        """Configure the model and expected vector shape."""
        self._model = model
        self.model_name = model_name
        self.dimensions = dimensions

    def embed_text(self, text: str) -> list[float]:
        """Generate one validated vector for a non-empty text."""
        return self.embed_texts([text])[0]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate validated vectors for a non-empty batch of texts."""
        if not texts or any(
            not isinstance(text, str) or not text.strip() for text in texts
        ):
            raise ValueError("Embedding inputs must be non-empty strings")

        vectors = [
            [float(value) for value in vector]
            for vector in self._model.embed(texts)
        ]
        if len(vectors) != len(texts):
            raise ValueError("Embedding count does not match the number of input texts")
        if any(
            len(vector) != self.dimensions
            or any(not math.isfinite(value) for value in vector)
            for vector in vectors
        ):
            raise ValueError(
                f"{self.model_name} must return finite {self.dimensions}-dimensional vectors"
            )
        return vectors


def create_default_text_embedder() -> TextEmbeddingGenerator:
    """Create the configured FastEmbed model and its validated text interface."""
    return TextEmbeddingGenerator(
        model=TextEmbedding(model_name=EMBEDDING_MODEL),
        model_name=EMBEDDING_MODEL,
        dimensions=EMBEDDING_DIMENSIONS,
    )
