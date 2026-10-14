import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mcp_url: str = "http://127.0.0.1:8788/mcp/"
    dry_run: bool = True
    allow_game_actions: bool = False
    dedicated_test_save: str = ""
    test_save_confirmed: bool = False
    mock_ai: bool = False
    groq_api_key: SecretStr = SecretStr("")
    ai_gateway_api_key: SecretStr = SecretStr("")
    groq_model: str = "openai/gpt-oss-20b"
    jev_model: str = "typesafe-ai/jev"
    timeout_seconds: float = Field(default=30, gt=0, le=120)

    @field_validator("mcp_url")
    @classmethod
    def local_endpoint(cls, value):
        parsed = urlsplit(value)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("MCP endpoint must be local HTTP")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("MCP URL must not contain credentials, query or fragment")
        return value

    @classmethod
    def from_env(cls):
        load_dotenv(ROOT / ".env", override=False)
        return cls.model_validate({name: os.environ[name.upper()] for name in cls.model_fields
                                   if name.upper() in os.environ})
