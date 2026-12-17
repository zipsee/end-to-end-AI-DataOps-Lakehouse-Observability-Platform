from __future__ import annotations

import unittest

from dataops_copilot.infra.health import (
    parse_host_port,
    wait_for_dependency,
)


class TestHealthChecks(unittest.TestCase):
    def test_parse_host_port_extracts_target_without_credentials(self) -> None:
        host, port = parse_host_port("postgresql+psycopg://user:secret@db.internal:5439/dataops")
        self.assertEqual((host, port), ("db.internal", 5439))

    def test_parse_host_port_uses_default_when_port_omitted(self) -> None:
        host, port = parse_host_port("postgresql://user:secret@localhost/dataops")
        self.assertEqual((host, port), ("localhost", 5432))

    def test_parse_host_port_rejects_missing_host(self) -> None:
        with self.assertRaisesRegex(ValueError, "missing a hostname"):
            parse_host_port("postgresql:///dataops")

    def test_wait_for_dependency_succeeds_on_first_try_without_sleeping(self) -> None:
        sleeps: list[float] = []

        result = wait_for_dependency(
            service="postgres",
            target="localhost:5432",
            probe=lambda: None,
            sleep_fn=sleeps.append,
        )

        self.assertTrue(result.healthy)
        self.assertEqual(result.attempts, 1)
        self.assertIsNone(result.last_error)
        self.assertEqual(sleeps, [])

    def test_wait_for_dependency_retries_with_capped_exponential_backoff(self) -> None:
        attempts = 0
        sleeps: list[float] = []

        def flaky_probe() -> None:
            nonlocal attempts
            attempts += 1
            if attempts < 4:
                raise ConnectionRefusedError("still starting")

        result = wait_for_dependency(
            service="minio",
            target="http://localhost:9000/minio/health/live",
            probe=flaky_probe,
            max_attempts=5,
            base_delay_seconds=0.5,
            max_delay_seconds=1.2,
            sleep_fn=sleeps.append,
        )

        self.assertTrue(result.healthy)
        self.assertEqual(result.attempts, 4)
        self.assertEqual(sleeps, [0.5, 1.0, 1.2])

    def test_wait_for_dependency_reports_failure_after_exhausting_retries(self) -> None:
        sleeps: list[float] = []

        def always_fail() -> None:
            raise TimeoutError("timed out")

        result = wait_for_dependency(
            service="postgres",
            target="localhost:5432",
            probe=always_fail,
            max_attempts=3,
            base_delay_seconds=0.25,
            sleep_fn=sleeps.append,
        )

        self.assertFalse(result.healthy)
        self.assertEqual(result.attempts, 3)
        self.assertEqual(result.last_error, "TimeoutError: timed out")
        self.assertEqual(sleeps, [0.25, 0.5])


if __name__ == "__main__":
    unittest.main()
