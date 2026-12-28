import unittest
from unittest.mock import patch

import main
from schemas.rerank_req import RerankCandidate, RerankRequest


class RerankerApiTests(unittest.TestCase):
    def test_returns_candidates_with_cross_encoder_scores(self):
        candidate = RerankCandidate(
            bill_id="hr1-119",
            content="Bill title and summary",
            relevance=0.02,
        )
        request = RerankRequest(searchQuery="health care", candidates=[candidate])

        with patch.object(
            main.Reranker,
            "rank",
            return_value=[(candidate, 0.75)],
        ):
            result = main.rerank_candidates(request)

        self.assertEqual(result, [candidate.model_copy(update={"relevance": 0.75})])


if __name__ == "__main__":
    unittest.main()
