import re
import time
from typing import Any, Callable, Iterable, TypeVar
from functools import wraps

import requests

from config import REQUEST_TIMEOUT_SECONDS


class ApiError(RuntimeError):
    """Small, readable wrapper for external API failures."""


def retry_request(max_retries: int = 3, backoff_factor: float = 2.0):
    """Decorator to retry transient failures with exponential backoff."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            attempt = 0
            while attempt < max_retries:
                try:
                    return func(*args, **kwargs)
                except (requests.RequestException, ApiError) as exc:
                    if not _is_retryable_error(exc):
                        raise
                    attempt += 1
                    if attempt == max_retries:
                        raise
                    time.sleep(backoff_factor ** attempt)
        return wrapper
    return decorator


def _is_retryable_error(exc: Exception) -> bool:
    status = getattr(getattr(exc, "response", None), "status_code", None)
    if status in {429, 500, 502, 503, 504}:
        return True
    message = str(exc).lower()
    return "429" in message or "rate" in message or "timeout" in message


def post_json(
    url: str,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout: int = REQUEST_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    response = requests.post(url, headers=headers, json=payload, timeout=timeout)
    retry_after = response.headers.get("Retry-After")
    if response.status_code == 429 and retry_after:
        try:
            time.sleep(min(float(retry_after), 60))
        except ValueError:
            pass

    try:
        data = response.json() if response.content else {}
    except ValueError as exc:
        raise ApiError(f"{url} returned non-JSON response ({response.status_code})") from exc

    if response.status_code >= 400:
        detail = data.get("detail") or data.get("error") or data.get("error_code") or data
        raise ApiError(f"{url} failed with HTTP {response.status_code}: {detail}")

    return data


def normalize_domain(value: str) -> str:
    domain = value.strip().lower()
    domain = re.sub(r"^https?://", "", domain)
    domain = re.sub(r"^www\.", "", domain)
    domain = domain.split("/", 1)[0].split("?", 1)[0]
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.[a-z]{2,}", domain):
        raise ValueError(f"Invalid domain: {value}")
    return domain


def is_valid_email(value: str | None) -> bool:
    if not value:
        return False
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value.strip()) is not None


T = TypeVar("T")


def dedupe_by(items: Iterable[T], key_func: Callable[[T], str | None]) -> list[T]:
    seen: set[str] = set()
    unique: list[T] = []
    for item in items:
        key = key_func(item)
        if not key:
            continue
        lowered = key.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        unique.append(item)
    return unique


def print_step(title: str):
    print(f"\n[{title.center(40, '=')}]\n")
