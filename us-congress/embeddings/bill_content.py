import html
import re
from collections.abc import Mapping

MAX_CHUNK_CHARS = 6000


def _plain_text(value: object | None) -> str:
    """Convert bill text or summary HTML into normalized plain text."""
    text = str(value or "")
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</(?:p|div|li|h[1-6])\s*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]*>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*", "\n", text).strip()


def _split_text(text: str, max_chars: int) -> list[str]:
    """Split text into bounded chunks, preferring whitespace boundaries."""
    if max_chars < 1:
        raise ValueError("max_chars must be positive")

    chunks = []
    remainder = text.strip()
    while len(remainder) > max_chars:
        split_at = remainder.rfind(" ", 0, max_chars + 1)
        if split_at < max_chars * 0.6:
            split_at = max_chars
        chunks.append(remainder[:split_at].strip())
        remainder = remainder[split_at:].strip()

    if remainder:
        chunks.append(remainder)
    return chunks


def bill_chunks(
    bill: Mapping[str, object],
    max_chars: int = MAX_CHUNK_CHARS,
) -> list[str]:
    """Build bounded, title-contextualized chunks from a bill and its summaries."""
    bill_id = str(bill["bill_id"])
    title = (
        _plain_text(bill.get("title"))
        or _plain_text(bill.get("official_title"))
        or _plain_text(bill.get("short_title"))
        or f"Bill {bill_id}"
    )
    context = "\n".join(
        part
        for part in (
            f"Bill {bill_id}",
            f"Title: {title}",
            (
                f"Policy area: {_plain_text(bill['policy_area'])}"
                if bill.get("policy_area")
                else ""
            ),
        )
        if part
    )

    summaries = bill.get("summaries") or []
    summary_chunks = []
    if isinstance(summaries, list):
        for summary in summaries:
            if not isinstance(summary, Mapping):
                continue
            summary_text = _plain_text(summary.get("summary_text"))
            if not summary_text:
                continue
            action_desc = _plain_text(summary.get("action_desc"))
            heading = f"Summary ({action_desc}):" if action_desc else "Summary:"
            summary_chunks.append(f"{heading}\n{summary_text}")

    if summary_chunks:
        source = "\n\n".join(summary_chunks)
    else:
        source = "\n".join(
            part
            for part in (
                (
                    f"Short title: {_plain_text(bill['short_title'])}"
                    if bill.get("short_title")
                    and _plain_text(bill["short_title"]) != title
                    else ""
                ),
                (
                    f"Popular title: {_plain_text(bill['popular_title'])}"
                    if bill.get("popular_title")
                    else ""
                ),
                (
                    f"Latest action: {_plain_text(bill['latest_action'])}"
                    if bill.get("latest_action")
                    else ""
                ),
            )
            if part
        )

    if not source:
        return _split_text(context, max_chars)

    content_limit = max_chars - len(context) - 2
    if content_limit < 1:
        raise ValueError("Bill context exceeds the maximum chunk size")
    return [
        f"{context}\n\n{chunk}"
        for chunk in _split_text(source, content_limit)
    ]
