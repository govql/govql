import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from reranker import RERANK_MODEL_NAME, Reranker


class RerankerTests(unittest.TestCase):
    def test_loads_model_once_when_first_rank_is_requested(self):
        model = Mock()
        model.predict.side_effect = [[0.1, 0.9], [0.2, 0.8]]
        cross_encoder = Mock(return_value=model)
        sentence_transformers = types.ModuleType("sentence_transformers")
        sentence_transformers.CrossEncoder = cross_encoder
        rows = [
            SimpleNamespace(content="first"),
            SimpleNamespace(content="second"),
        ]

        with (
            patch.object(Reranker, "_model", None),
            patch.dict(sys.modules, {"sentence_transformers": sentence_transformers}),
        ):
            first_result = Reranker.rank("query", rows)
            second_result = Reranker.rank("query", rows)

        cross_encoder.assert_called_once_with(RERANK_MODEL_NAME)
        self.assertEqual(first_result, [(rows[1], 0.9), (rows[0], 0.1)])
        self.assertEqual(second_result, [(rows[1], 0.8), (rows[0], 0.2)])
        self.assertEqual(
            model.predict.call_args_list[0].args[0],
            [("query", "first"), ("query", "second")],
        )

    def test_empty_candidates_do_not_load_model(self):
        with patch.object(Reranker, "_model", None), patch.object(
            Reranker,
            "_get_model",
        ) as get_model:
            self.assertEqual(Reranker.rank("query", []), [])

        get_model.assert_not_called()


if __name__ == "__main__":
    unittest.main()
