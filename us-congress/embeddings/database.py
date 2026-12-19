import json
import os
from types import TracebackType
from typing import Any

from psycopg import Connection, connect


class EmbeddingsDatabase:
    """Own a PostgreSQL connection and expose bill-embedding queries."""

    def __init__(self, database_url: str | None = None):
        """Open a connection using the supplied URL or `DATABASE_URL`."""
        database_url = database_url or os.getenv("DATABASE_URL")
        if not database_url:
            raise RuntimeError("DATABASE_URL is not set")
        self._connection: Connection[Any] = connect(database_url)

    def __enter__(self) -> "EmbeddingsDatabase":
        """Enter the connection transaction and return this database wrapper."""
        self._connection.__enter__()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """Commit or roll back the transaction and close its connection."""
        return self._connection.__exit__(exc_type, exc_value, traceback)

    def lock_bill(self, bill_id: str) -> bool:
        """Lock a bill row and report whether that bill exists."""
        with self._connection.cursor() as cursor:
            cursor.execute(
                "SELECT bill_id FROM bills WHERE bill_id = %s FOR UPDATE",
                (bill_id,),
            )
            return cursor.fetchone() is not None

    def try_advisory_lock(self) -> bool:
        """Acquire the scheduled generator's session-level advisory lock."""
        with self._connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_try_advisory_lock(hashtext('govql-bill-embeddings'))"
            )
            return cursor.fetchone()[0]

    def release_advisory_lock(self) -> None:
        """Release the scheduled generator's session-level advisory lock."""
        with self._connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_advisory_unlock(hashtext('govql-bill-embeddings'))"
            )

    def missing_bill_ids(self, limit: int) -> list[str]:
        """Return the next bill IDs that do not yet have embedding chunks."""
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT b.bill_id
                  FROM bills b
                 WHERE NOT EXISTS (
                       SELECT 1 FROM embeddings e WHERE e.bill_id = b.bill_id
                 )
                 ORDER BY b.id
                 LIMIT %s
                """,
                (limit,),
            )
            return [row[0] for row in cursor.fetchall()]

    def has_embeddings(self, bill_id: str) -> bool:
        """Check whether any embedding chunks are already stored for the bill."""
        with self._connection.cursor() as cursor:
            cursor.execute(
                "SELECT EXISTS (SELECT 1 FROM embeddings WHERE bill_id = %s)",
                (bill_id,),
            )
            return cursor.fetchone()[0]

    def check_connection(self) -> None:
        """Run a lightweight query to verify database connectivity."""
        with self._connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()

    def get_bill(self, bill_id: str) -> dict[str, object] | None:
        """Load a bill and its ordered CRS summaries for chunk generation."""
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT b.bill_id, b.title, b.official_title, b.short_title,
                       b.popular_title, b.policy_area, b.latest_action,
                       COALESCE(
                         jsonb_agg(
                           jsonb_build_object(
                             'action_desc', s.action_desc,
                             'summary_text', s.summary_text
                           )
                           ORDER BY s.version_code
                         ) FILTER (WHERE s.summary_text IS NOT NULL),
                         '[]'::jsonb
                       ) AS summaries
                  FROM bills b
                  LEFT JOIN bill_summaries s ON s.bill_id = b.bill_id
                 WHERE b.bill_id = %s
                 GROUP BY b.id
                """,
                (bill_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None

        (
            row_bill_id,
            title,
            official_title,
            short_title,
            popular_title,
            policy_area,
            latest_action,
            summaries,
        ) = row
        return {
            "bill_id": row_bill_id,
            "title": title,
            "official_title": official_title,
            "short_title": short_title,
            "popular_title": popular_title,
            "policy_area": policy_area,
            "latest_action": latest_action,
            "summaries": summaries,
        }

    def insert_embedding(
        self,
        bill_id: str,
        chunk_number: int,
        content: str,
        embedding: list[float],
    ) -> None:
        """Insert one bill content chunk and its vector."""
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO embeddings (bill_id, chunk_number, content, embedding)
                VALUES (%s, %s, %s, %s::vector)
                """,
                (bill_id, chunk_number, content, json.dumps(embedding)),
            )
