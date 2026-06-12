"""
Central application configuration via Pydantic BaseSettings.

All environment variables are validated at startup. Missing required values
raise a clear ValidationError with remediation guidance rather than failing
silently at the first boto3 / DB call.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # S3 — single bucket, session-folder layout
    bucket_name: str = "exl-genai-RateExtractionAgent"
    s3_inputs_prefix: str = "inputs"
    s3_outputs_prefix: str = "outputs"

    # Bedrock
    bedrock_model_id: str = "us.anthropic.claude-sonnet-4-6"
    aws_default_region: str = "us-east-1"

    # Aurora / Postgres (optional — in-memory checkpointer used when absent)
    database_url: str | None = None

    # Feature flags
    use_inline_pdf: bool = True

    # Inline MCP server port (FastMCP runs on this port inside the backend process)
    inline_mcp_port: int = 5100

    # Tunable thresholds
    drift_threshold: float = 0.3
    synthesis_threshold: int = 3
    max_corrections: int = 5
    max_llm_rounds: int = 16

    # Server
    port: int = 8123
    cors_origins: list[str] = ["http://localhost:3000"]

    # Database connection pool
    db_pool_min_size: int = 2
    db_pool_max_size: int = 10
    db_pool_max_idle: float = 60.0

    # S3 presigned URL TTLs (seconds)
    presigned_put_ttl: int = 300
    presigned_get_ttl: int = 86400

    # LLM thinking budgets (tokens)
    chat_thinking_budget: int = 5000
    plan_thinking_budget: int = 10000


# Module-level singleton — import `config` anywhere rather than re-reading env
config = AppConfig()
