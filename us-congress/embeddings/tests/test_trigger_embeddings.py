import unittest
from unittest.mock import patch
from urllib.error import URLError

import trigger_embeddings


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return b"generated"


class TriggerEmbeddingsTests(unittest.TestCase):
    def test_waits_for_health_before_triggering_generation(self):
        response = FakeResponse()
        with (
            patch.object(
                trigger_embeddings,
                "urlopen",
                side_effect=[URLError("connection refused"), response, response],
            ) as urlopen,
            patch.object(trigger_embeddings, "sleep") as sleep,
            patch("builtins.print"),
        ):
            trigger_embeddings.main()

        self.assertEqual(urlopen.call_count, 3)
        self.assertEqual(urlopen.call_args_list[0].args[0], trigger_embeddings.HEALTH_URL)
        self.assertEqual(urlopen.call_args_list[1].args[0], trigger_embeddings.HEALTH_URL)
        generate_request = urlopen.call_args_list[2].args[0]
        self.assertEqual(generate_request.full_url, trigger_embeddings.GENERATE_URL)
        self.assertEqual(generate_request.get_method(), "POST")
        sleep.assert_called_once_with(trigger_embeddings.HEALTH_RETRY_INTERVAL_SECONDS)

    def test_fails_explicitly_when_health_never_succeeds(self):
        with (
            patch.object(
                trigger_embeddings,
                "urlopen",
                side_effect=URLError("connection refused"),
            ),
            patch.object(trigger_embeddings, "HEALTH_MAX_ATTEMPTS", 2),
            patch.object(trigger_embeddings, "sleep"),
        ):
            with self.assertRaisesRegex(RuntimeError, "did not become healthy") as error:
                trigger_embeddings.wait_for_api()

        self.assertIsInstance(error.exception.__cause__, URLError)


if __name__ == "__main__":
    unittest.main()
