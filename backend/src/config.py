"""
Central application configuration via Pydantic BaseSettings.

All environment variables are validated at startup.  Missing required values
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
    bucket_name: str
    output_prefix: str = "output/"

    # Bedrock
    bedrock_model_id: str = "us.anthropic.claude-sonnet-4-20250514-v1:0"
    aws_default_region: str = "us-east-1"

    # MCP servers
    pdf_mcp_url: str = "http://localhost:5001/mcp"
    excel_mcp_url: str = "http://localhost:8017/mcp"
    excel_files_path: str = "/data/excel"
    # When set, a single Lambda endpoint replaces both Docker MCP servers
    lambda_mcp_url: str = ""

    # Aurora / Postgres (optional — in-memory checkpointer used when absent)
    database_url: str | None = None

    # Feature flags
    use_inline_pdf: bool = False

    # Tunable thresholds
    drift_threshold: float = 0.3
    synthesis_threshold: int = 3
    max_corrections: int = 5
    max_llm_rounds: int = 16


# Module-level singleton — import `config` anywhere rather than re-reading env
config = AppConfig()
