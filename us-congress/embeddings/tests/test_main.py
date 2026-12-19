import json
import os
import unittest
from contextlib import nullcontext
from unittest.mock import Mock, patch

import bill_embeddings
import database
import main
import vectors


class FakeEmbeddingModel:
    """Provide deterministic vectors for the injected-model test."""

    def __init__(self, vector):
        self.vector = vector
        self.documents = []

    def embed(self, documents):
        """Record model inputs and return one fake vector per input."""
        self.documents = list(documents)
        return [self.vector for _ in self.documents]


class FakeCursor:
    def __init__(
        self,
        bill_exists=True,
        has_embeddings=False,
        lock_acquired=True,
        missing_bill_ids=None,
    ):
        self.bill_exists = bill_exists
        self.has_embeddings = has_embeddings
        self.lock_acquired = lock_acquired
        self.bill_ids = missing_bill_ids or []
        self.result = None
        self.results = []
        self.statements = []

    def execute(self, query, params=()):
        self.statements.append((query, params))
        if "pg_try_advisory_lock" in query:
            self.result = (self.lock_acquired,)
        elif "pg_advisory_unlock" in query:
            self.result = (True,)
        elif "SELECT b.bill_id" in query and "NOT EXISTS" in query:
            self.results = [(bill_id,) for bill_id in self.bill_ids[: params[0]]]
        elif "SELECT bill_id FROM bills" in query:
            self.result = (params[0],) if self.bill_exists else None
        elif "SELECT EXISTS" in query:
            self.result = (self.has_embeddings,)
        elif "LEFT JOIN bill_summaries" in query:
            self.result = (
                params[0],
                "Health Act",
                None,
                None,
                None,
                "Health",
                None,
                [{"action_desc": "Introduced", "summary_text": "Expands access to care."}],
            )
        elif "INSERT INTO embeddings" in query:
            self.result = None

    def fetchone(self):
        return self.result

    def fetchall(self):
        return self.results


class FakeConnection:
    def __init__(self, cursor):
        self.fake_cursor = cursor
        self.exit_args = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.exit_args = (exc_type, exc_value, traceback)
        return False

    def cursor(self):
        return nullcontext(self.fake_cursor)


class SetEmbeddingsTests(unittest.TestCase):
    def test_text_embedding_generator_uses_injected_model(self):
        model = FakeEmbeddingModel([0.25, 0.75])
        generator = vectors.TextEmbeddingGenerator(
            model=model,
            model_name="test-model",
            dimensions=2,
        )

        vector = generator.embed_text("health care")

        self.assertEqual(vector, [0.25, 0.75])
        self.assertEqual(model.documents, ["health care"])

    def test_query_endpoint_returns_model_dimension_and_vector(self):
        vector = [0.1] * vectors.EMBEDDING_DIMENSIONS
        with patch.object(main.text_embedder, "embed_text", return_value=vector):
            result = main.embed_query(main.EmbedQueryRequest(input="health care"))

        self.assertEqual(result["model"], vectors.EMBEDDING_MODEL)
        self.assertEqual(result["dimensions"], vectors.EMBEDDING_DIMENSIONS)
        self.assertEqual(result["embedding"], vector)

    def test_creates_chunks_for_text_bill_id(self):
        cursor = FakeCursor()
        connection = FakeConnection(cursor)
        vector = [0.1] * vectors.EMBEDDING_DIMENSIONS
        text_embedder = Mock()
        text_embedder.embed_texts.return_value = [vector]
        creator = bill_embeddings.BillEmbeddingCreator(text_embedder)
        with (
            patch.dict(os.environ, {"DATABASE_URL": "postgresql://test"}),
            patch.object(
                database,
                "connect",
                return_value=connection,
            ),
            patch.object(main, "bill_embedding_creator", creator),
        ):
            result = main.set_embeddings("hr1-119")

        inserts = [
            (query, params)
            for query, params in cursor.statements
            if "INSERT INTO embeddings" in query
        ]
        self.assertEqual(result, {"bill_id": "hr1-119", "created": True, "chunks": 1})
        self.assertEqual(len(inserts), 1)
        self.assertEqual(inserts[0][1][0:2], ("hr1-119", 0))
        self.assertIn("Expands access to care.", inserts[0][1][2])
        self.assertEqual(
            len(json.loads(inserts[0][1][3])),
            vectors.EMBEDDING_DIMENSIONS,
        )
        self.assertIsNotNone(connection.exit_args)
        text_embedder.embed_texts.assert_called_once()

    def test_does_not_embed_or_write_when_bill_already_has_vectors(self):
        cursor = FakeCursor(has_embeddings=True)
        connection = FakeConnection(cursor)
        text_embedder = Mock()
        creator = bill_embeddings.BillEmbeddingCreator(text_embedder)
        with (
            patch.dict(os.environ, {"DATABASE_URL": "postgresql://test"}),
            patch.object(
                database,
                "connect",
                return_value=connection,
            ),
            patch.object(main, "bill_embedding_creator", creator),
        ):
            result = main.set_embeddings("hr1-119")

        self.assertEqual(result, {"bill_id": "hr1-119", "created": False, "chunks": 0})
        self.assertFalse(any("INSERT INTO embeddings" in query for query, _ in cursor.statements))
        text_embedder.embed_texts.assert_not_called()
        self.assertIsNotNone(connection.exit_args)

    def test_returns_not_found_for_unknown_bill(self):
        cursor = FakeCursor(bill_exists=False)
        with (
            patch.dict(os.environ, {"DATABASE_URL": "postgresql://test"}),
            patch.object(
                database,
                "connect",
                return_value=FakeConnection(cursor),
            ),
        ):
            with self.assertRaises(main.HTTPException) as error:
                main.set_embeddings("hr999-999")

        self.assertEqual(error.exception.status_code, 404)

    def test_scheduled_generation_is_bounded_and_releases_its_lock(self):
        cursor = FakeCursor(missing_bill_ids=["hr1-119"])
        vector = [0.1] * vectors.EMBEDDING_DIMENSIONS
        text_embedder = Mock()
        text_embedder.embed_texts.return_value = [vector]
        creator = bill_embeddings.BillEmbeddingCreator(text_embedder)

        with (
            patch.dict(os.environ, {"DATABASE_URL": "postgresql://test"}),
            patch.object(database, "connect", return_value=FakeConnection(cursor)),
        ):
            result = creator.create_missing(max_bills=1)

        self.assertEqual(
            result,
            {"processed": 1, "skipped": False, "batch_limit_reached": True},
        )
        self.assertTrue(any("pg_advisory_unlock" in query for query, _ in cursor.statements))
        missing_query = next(
            (query, params)
            for query, params in cursor.statements
            if "NOT EXISTS" in query
        )
        self.assertEqual(missing_query[1], (1,))

    def test_scheduled_generation_skips_when_another_run_holds_its_lock(self):
        cursor = FakeCursor(lock_acquired=False)
        text_embedder = Mock()
        creator = bill_embeddings.BillEmbeddingCreator(text_embedder)

        with (
            patch.dict(os.environ, {"DATABASE_URL": "postgresql://test"}),
            patch.object(database, "connect", return_value=FakeConnection(cursor)),
        ):
            result = creator.create_missing()

        self.assertEqual(result, {"processed": 0, "skipped": True})
        self.assertFalse(any("NOT EXISTS" in query for query, _ in cursor.statements))
        text_embedder.embed_texts.assert_not_called()


if __name__ == "__main__":
    unittest.main()
