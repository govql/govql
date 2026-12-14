"""Exercise the configured embedding model against representative bill searches.

Each query is embedded alongside the formatted bill-chunk corpus, then ranked by
cosine similarity. The top-three relevant results and explicit hard negatives
(opposing meanings, lexical distractors, and a globally unrelated bill) drive
pass/fail. Bottom-three matches are reported for context only: many unrelated
chunks can be valid low-similarity results, so exact bottom-three membership is
not a reliable quality gate. The report also includes average embedding time.
"""

import math
import time
import unittest

from tests.benchmark.test_bill_chunks import (
    BILL_CHUNKS,
    BROAD_BILL_IDS,
    UNRELATED_BILL_IDS,
)
from tests.benchmark.test_input_texts import TEST_INPUTS
from vectors import create_default_text_embedder

TOP_K = 3
MIN_RANKING_SUCCESS = 0.8


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    """Return cosine similarity for two equally sized embedding vectors."""
    if len(left) != len(right):
        raise ValueError("Embedding vectors must have matching dimensions")

    dot_product = math.fsum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(math.fsum(value * value for value in left))
    right_norm = math.sqrt(math.fsum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        raise ValueError("Cosine similarity is undefined for a zero vector")
    return dot_product / (left_norm * right_norm)


class EmbeddingRankingBenchmark(unittest.TestCase):
    """Measure semantic ranking quality and generation time for the configured model."""

    @classmethod
    def setUpClass(cls):
        """Embed the corpus and all benchmark inputs once for consistent comparisons."""
        cls.embedder = create_default_text_embedder()
        documents = [chunk["content"] for chunk in BILL_CHUNKS] + [
            case["input"] for case in TEST_INPUTS
        ]
        started = time.perf_counter()
        embeddings = cls.embedder.embed_texts(documents)
        cls.embedding_seconds = time.perf_counter() - started
        cls.chunk_embeddings = embeddings[: len(BILL_CHUNKS)]
        cls.input_embeddings = embeddings[len(BILL_CHUNKS) :]

        cls.results = {}
        for case, query_vector in zip(TEST_INPUTS, cls.input_embeddings):
            ranked = sorted(
                (
                    (
                        chunk["bill_id"],
                        _cosine_similarity(query_vector, chunk_vector),
                    )
                    for chunk, chunk_vector in zip(BILL_CHUNKS, cls.chunk_embeddings)
                ),
                key=lambda result: result[1],
                reverse=True,
            )
            cls.results[case["name"]] = ranked

    @classmethod
    def tearDownClass(cls):
        """Print aggregate ranking accuracy, mismatches, and per-text inference time."""
        total_high = total_expected_high = 0
        total_low = total_expected_low = 0
        high_mismatches = []

        for case in TEST_INPUTS:
            ranked = cls.results[case["name"]]
            actual_high = ranked[:TOP_K]
            actual_low = ranked[-TOP_K:]
            expected_high = set(case["expected_high"])
            expected_low = set(case["expected_low"])
            high_hits = len({bill_id for bill_id, _ in actual_high} & expected_high)
            low_hits = len({bill_id for bill_id, _ in actual_low} & expected_low)
            total_high += high_hits
            total_expected_high += len(expected_high)
            total_low += low_hits
            total_expected_low += len(expected_low)

            disfavored = set(case["opposing"]) | set(case["lexical_distractors"])
            unexpected_high = {bill_id for bill_id, _ in actual_high} & disfavored
            if (
                high_hits < len(expected_high)
                or unexpected_high
                or {bill_id for bill_id, _ in actual_high} & UNRELATED_BILL_IDS
            ):
                high_mismatches.append((case, actual_high, actual_low))

        average_ms = (
            cls.embedding_seconds / (len(BILL_CHUNKS) + len(TEST_INPUTS)) * 1000
        )
        high_rate = total_high / total_expected_high
        low_rate = total_low / total_expected_low
        print(f"\nEmbedding benchmark model: {cls.embedder.model_name}")
        print(
            "actual_high_similarities/expected_high_similarities "
            f"{total_high}/{total_expected_high} [{high_rate:.1%} success]"
        )
        print(
            "actual_low_similarities/expected_low_similarities "
            f"{total_low}/{total_expected_low} "
            f"[{low_rate:.1%} informational; not a pass/fail gate]"
        )
        if high_mismatches:
            print("Highest mismatches:")
            seen = set()
            for case, actual_high, actual_low in high_mismatches:
                if case["name"] in seen:
                    continue
                seen.add(case["name"])
                print(
                    f"  {case['name']}: expected high={case['expected_high']}; "
                    f"actual high={_format_ranked(actual_high)}"
                )
                print(
                    f"    expected low={case['expected_low']}; "
                    f"actual low={_format_ranked(actual_low)}"
                )
        else:
            print("Highest mismatches: none")
        print(
            "Bottom-three accuracy is informational; only top-three ranking "
            "and hard-negative checks affect the test result."
        )
        print(f"Average embedding generation time: {average_ms:.2f} ms/text")

    def test_expected_chunks_rank_in_top_three(self):
        """Require at least 80% of expected relevant chunks across all inputs."""
        hits = 0
        expected = 0
        for case in TEST_INPUTS:
            with self.subTest(case=case["name"]):
                actual = {bill_id for bill_id, _ in self.results[case["name"]][:TOP_K]}
                matches = actual & set(case["expected_high"])
                hits += len(matches)
                expected += len(case["expected_high"])
                self.assertGreaterEqual(
                    len(matches),
                    math.ceil(len(case["expected_high"]) * (2 / 3)),
                    f"Expected relevant chunks missing from top {TOP_K}: "
                    f"{set(case['expected_high']) - actual}",
                )
                self.assertFalse(
                    actual
                    & (
                        set(case["opposing"])
                        | set(case["lexical_distractors"])
                    ),
                    f"Disfavored chunks ranked in top {TOP_K}: "
                    f"{actual & (set(case['opposing']) | set(case['lexical_distractors']))}",
                )
                self.assertFalse(
                    actual & UNRELATED_BILL_IDS,
                    f"Globally unrelated chunks ranked in top {TOP_K}: "
                    f"{actual & UNRELATED_BILL_IDS}",
                )
        self.assertGreaterEqual(hits / expected, MIN_RANKING_SUCCESS)

    def test_broad_appropriations_bill_is_expected_for_budget_query(self):
        """Keep the broad appropriations fixture represented in the budget case."""
        corpus_ids = {chunk["bill_id"] for chunk in BILL_CHUNKS}
        expected_high_ids = {
            bill_id
            for case in TEST_INPUTS
            for bill_id in case["expected_high"]
        }
        self.assertTrue(BROAD_BILL_IDS <= corpus_ids)
        self.assertTrue(BROAD_BILL_IDS <= expected_high_ids)

def _format_ranked(results: list[tuple[str, float]]) -> str:
    """Format ranked chunk identifiers and similarities for the benchmark report."""
    return ", ".join(f"{bill_id} ({score:.3f})" for bill_id, score in results)


if __name__ == "__main__":
    unittest.main()