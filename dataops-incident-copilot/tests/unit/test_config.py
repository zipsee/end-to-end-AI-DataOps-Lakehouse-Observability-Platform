from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pydantic import ValidationError

from dataops_copilot.config import Settings, get_settings


def _base_env() -> dict[str, str]:
    return {
        "APP_ENV": "ci",
        "LOG_LEVEL": "INFO",
        "POSTGRES_DSN": "postgresql+psycopg://user:supersecret@localhost:5432/dataops",
        "MINIO_ENDPOINT": "http://localhost:9000/",
        "MINIO_ACCESS_KEY": "minioadmin",
        "MINIO_SECRET_KEY": "miniopassword",
        "LLM_PROVIDER": "none",
        "LLM_API_KEY": "",
    }


class TestSettings(unittest.TestCase):
    def tearDown(self) -> None:
        get_settings.cache_clear()

    def test_loads_valid_env_masks_secrets_and_normalizes_endpoint(self) -> None:
        settings = Settings.from_env(environ=_base_env(), env_file=None)

        self.assertEqual(settings.app_env, "ci")
        self.assertEqual(settings.minio_endpoint, "http://localhost:9000")
        self.assertEqual(settings.llm_provider, "none")
        self.assertIsNone(settings.llm_api_key)
        self.assertNotIn("supersecret", repr(settings))
        self.assertNotIn("miniopassword", str(settings))
        self.assertTrue(settings.postgres_dsn.get_secret_value().endswith("/dataops"))

    def test_missing_required_postgres_dsn_fails_fast(self) -> None:
        env = _base_env()
        env.pop("POSTGRES_DSN")

        with self.assertRaises(ValidationError):
            Settings.from_env(environ=env, env_file=None)

    def test_rejects_invalid_minio_endpoint_scheme(self) -> None:
        env = _base_env()
        env["MINIO_ENDPOINT"] = "ftp://localhost:9000"

        with self.assertRaisesRegex(ValidationError, "MINIO_ENDPOINT must start"):
            Settings.from_env(environ=env, env_file=None)

    def test_rejects_non_postgres_dsn(self) -> None:
        env = _base_env()
        env["POSTGRES_DSN"] = "mysql://user:pass@localhost:3306/dataops"

        with self.assertRaisesRegex(ValidationError, "PostgreSQL URI scheme"):
            Settings.from_env(environ=env, env_file=None)

    def test_cloud_llm_provider_requires_api_key(self) -> None:
        env = _base_env()
        env["LLM_PROVIDER"] = "gemini"
        env["LLM_API_KEY"] = "   "

        with self.assertRaisesRegex(ValidationError, "LLM_API_KEY is required"):
            Settings.from_env(environ=env, env_file=None)

    def test_bedrock_does_not_require_static_api_key(self) -> None:
        env = _base_env()
        env["LLM_PROVIDER"] = "bedrock"
        env["LLM_API_KEY"] = ""

        settings = Settings.from_env(environ=env, env_file=None)
        self.assertEqual(settings.llm_provider, "bedrock")

    def test_environ_overrides_env_file_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            env_path = Path(tmp_dir) / ".env"
            env_path.write_text(
                "\n".join(
                    [
                        "# local config",
                        "APP_ENV=local",
                        "POSTGRES_DSN=postgresql://u:p@db-file:5432/dataops",
                        "MINIO_ENDPOINT=http://minio-file:9000",
                        "MINIO_ACCESS_KEY=filekey",
                        "MINIO_SECRET_KEY=filesecret",
                    ]
                ),
                encoding="utf-8",
            )
            settings = Settings.from_env(
                environ={"APP_ENV": "prod", "MINIO_ENDPOINT": "https://s3.internal:9443/"},
                env_file=env_path,
            )

            self.assertEqual(settings.app_env, "prod")
            self.assertEqual(settings.minio_endpoint, "https://s3.internal:9443")
            self.assertEqual(settings.minio_access_key, "filekey")

    def test_get_settings_is_cached(self) -> None:
        with mock.patch.dict("os.environ", _base_env(), clear=True):
            first = get_settings()
            second = get_settings()
            self.assertIs(first, second)


if __name__ == "__main__":
    unittest.main()
