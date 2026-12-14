from urllib.request import Request, urlopen


def main() -> None:
    """Trigger the local embedding API so the model stays loaded in one process."""
    request = Request("http://127.0.0.1:4100/generate", method="POST")
    with urlopen(request, timeout=3600) as response:
        print(response.read().decode("utf-8"))


if __name__ == "__main__":
    main()
