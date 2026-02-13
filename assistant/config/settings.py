from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class OllamaSettings(BaseModel):
    host: str = "http://localhost:11434"
    model: str = "phi3:mini"
    context_window: int = 2048


class ClaudeSettings(BaseModel):
    api_key: str = ""
    model: str = "claude-sonnet-4-5-20250929"


class RoutingSettings(BaseModel):
    confidence_threshold: float = 0.6
    max_local_words: int = 50
    escalation_keywords: list[str] = Field(default_factory=lambda: [
        "explain in detail",
        "write code",
        "analyze",
        "compare",
        "essay",
        "summarize this article",
        "help me understand",
        "step by step",
        "pros and cons",
    ])


class HomeAssistantSettings(BaseModel):
    url: str = ""
    token: str = ""


class PluginSettings(BaseModel):
    shell_timeout: int = 30
    shell_confirm: bool = True
    weather_default_location: str = "auto"
    enabled_plugins: list[str] = Field(
        default_factory=lambda: ["system", "web", "smart_home"]
    )


class Settings(BaseSettings):
    cli_prompt: str = "You> "
    max_context_turns: int = 10
    debug: bool = False
    ollama: OllamaSettings = OllamaSettings()
    claude: ClaudeSettings = ClaudeSettings()
    routing: RoutingSettings = RoutingSettings()
    homeassistant: HomeAssistantSettings = HomeAssistantSettings()
    plugins: PluginSettings = PluginSettings()

    model_config = {"env_prefix": "ASSISTANT_", "env_nested_delimiter": "__"}


def _project_root() -> Path:
    """Walk up from this file to find the project root (contains pyproject.toml)."""
    p = Path(__file__).resolve().parent
    while p != p.parent:
        if (p / "pyproject.toml").exists():
            return p
        p = p.parent
    return Path(__file__).resolve().parent.parent.parent


def _deep_merge(base: dict, override: dict) -> dict:
    """Recursively merge override into base. Override values win."""
    merged = base.copy()
    for key, value in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_settings() -> Settings:
    """Load settings from config.default.yaml, config.yaml overrides, and env vars.

    Precedence (highest wins):
      1. Environment variables (ANTHROPIC_API_KEY, ASSISTANT_*)
      2. config.yaml (gitignored, user secrets)
      3. config.default.yaml (committed defaults)
    """
    root = _project_root()

    # Load committed defaults
    defaults_path = root / "config.default.yaml"
    file_values: dict[str, Any] = {}
    if defaults_path.exists():
        with open(defaults_path) as f:
            file_values = yaml.safe_load(f) or {}

    # Merge user overrides on top
    user_path = root / "config.yaml"
    if user_path.exists():
        with open(user_path) as f:
            user_values = yaml.safe_load(f) or {}
        file_values = _deep_merge(file_values, user_values)

    # Let ANTHROPIC_API_KEY env var populate claude.api_key
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if api_key:
        claude_cfg = file_values.get("claude", {})
        if not claude_cfg.get("api_key"):
            claude_cfg["api_key"] = api_key
            file_values["claude"] = claude_cfg

    return Settings(**file_values)
