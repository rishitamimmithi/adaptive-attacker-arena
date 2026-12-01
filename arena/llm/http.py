"""One HTTP helper with retries, used by every provider."""

from __future__ import annotations

import time

import requests

from arena.llm.base import LLMError

# Worth retrying: rate limits and temporary server trouble.
RETRY_STATUS = {429, 500, 502, 503, 504}
MAX_WAIT_S = 60.0


def post_json(
    url: str,
    payload: dict,
    headers: dict | None = None,
    timeout_s: float = 600.0,
    retries: int = 4,
    sleep=time.sleep,
) -> dict:
    """POST JSON and return the decoded reply.

    Error messages include the URL, status and response body, never the request
    headers, so an API key cannot end up in a log file.
    """
    last_error = ""
    for attempt in range(retries + 1):
        wait = min(2.0**attempt, MAX_WAIT_S)
        try:
            reply = requests.post(url, json=payload, headers=headers, timeout=timeout_s)
        except (requests.ConnectionError, requests.Timeout) as error:
            last_error = f"{type(error).__name__} while calling {url}"
        else:
            if reply.status_code == 200:
                return reply.json()
            last_error = f"HTTP {reply.status_code} from {url}: {reply.text[:500]}"
            if reply.status_code not in RETRY_STATUS:
                raise LLMError(last_error)
            retry_after = reply.headers.get("retry-after", "")
            if retry_after.replace(".", "", 1).isdigit():
                wait = min(float(retry_after), MAX_WAIT_S)
        if attempt < retries:
            sleep(wait)
    raise LLMError(f"Gave up after {retries + 1} attempts. {last_error}")
