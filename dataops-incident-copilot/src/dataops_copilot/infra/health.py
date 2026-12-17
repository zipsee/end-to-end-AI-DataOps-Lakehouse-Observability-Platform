from __future__ import annotations

import socket
import time
from collections.abc import Callable
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import urlopen


@dataclass(frozen=True)
class HealthCheckResult:
    """Structured outcome of a dependency readiness check."""

    service: str
    target: str
    healthy: bool
    attempts: int
    last_error: str | None = None


def parse_host_port(dsn: str, default_port: int = 5432) -> tuple[str, int]:
    """Extract host and port from a database DSN without exposing credentials."""
    parsed = urlparse(dsn)
    if not parsed.hostname:
        raise ValueError("Database DSN is missing a hostname")
    port = parsed.port if parsed.port is not None else default_port
    return parsed.hostname, port


def probe_tcp(host: str, port: int, timeout_seconds: float = 2.0) -> None:
    """Attempt a short TCP handshake to verify network reachability."""
    with socket.create_connection((host, port), timeout=timeout_seconds):
        return


def probe_http(url: str, timeout_seconds: float = 2.0) -> None:
    """Verify that an HTTP health endpoint responds with a 2xx status code."""
    try:
        with urlopen(url, timeout=timeout_seconds) as response:
            status = getattr(response, "status", 200)
            if status >= 400:
                raise RuntimeError(f"Unhealthy HTTP status: {status}")
    except HTTPError as exc:
        raise RuntimeError(f"HTTP check failed with status {exc.code}") from exc
    except URLError as exc:
        raise RuntimeError(f"HTTP connection error: {exc.reason}") from exc


def wait_for_dependency(
    service: str,
    target: str,
    probe: Callable[[], None],
    *,
    max_attempts: int = 5,
    base_delay_seconds: float = 0.5,
    max_delay_seconds: float = 8.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> HealthCheckResult:
    """Retry a dependency readiness probe with capped exponential backoff."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")
    if base_delay_seconds < 0:
        raise ValueError("base_delay_seconds must be >= 0")

    last_error: str | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            probe()
            return HealthCheckResult(
                service=service,
                target=target,
                healthy=True,
                attempts=attempt,
                last_error=None,
            )
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < max_attempts:
                delay = min(base_delay_seconds * (2 ** (attempt - 1)), max_delay_seconds)
                sleep_fn(delay)

    return HealthCheckResult(
        service=service,
        target=target,
        healthy=False,
        attempts=max_attempts,
        last_error=last_error,
    )
