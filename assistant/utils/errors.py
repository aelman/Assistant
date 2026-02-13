class AssistantError(Exception):
    """Base exception for the assistant."""


class LLMUnavailableError(AssistantError):
    """Raised when no LLM backend is reachable."""


class PluginError(AssistantError):
    """Raised by plugins on execution failure."""


class ConfigError(AssistantError):
    """Raised on configuration problems."""


class EscalationError(AssistantError):
    """Raised when Claude escalation fails."""
