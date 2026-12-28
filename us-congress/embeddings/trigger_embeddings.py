from time import sleep
from urllib.error import URLError
from urllib.request import Request, urlopen

HEALTH_URL = "http://127.0.0.1:4100/health"
GENERATE_URL = "http://127.0.0.1:4100/generate"
HEALTH_MAX_ATTEMPTS = 60
HEALTH_RETRY_INTERVAL_SECONDS = 5


def wait_for_api() -> None:
    """Poll the local health endpoint with a bounded retry window."""
    for attempt in range(HEALTH_MAX_ATTEMPTS):
        try:
            with urlopen(HEALTH_URL, timeout=2):
                return
        except URLError as error:
            if attempt == HEALTH_MAX_ATTEMPTS - 1:
                raise RuntimeError(
                    f"Embeddings API did not become healthy after "
                    f"{HEALTH_MAX_ATTEMPTS} attempts"
                ) from error
            sleep(HEALTH_RETRY_INTERVAL_SECONDS)


def main() -> None:
    """Trigger the local embedding API so the model stays loaded in one process."""
    wait_for_api()
    request = Request(GENERATE_URL, method="POST")
    with urlopen(request, timeout=3600) as response:
        print(response.read().decode("utf-8"))


if __name__ == "__main__":
    main()
