from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from assistant.llm.models import IntentCategory


class ActionPlugin(ABC):
    """Base class for all action plugins."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name of this plugin."""
        ...

    @property
    @abstractmethod
    def handled_intents(self) -> set[IntentCategory]:
        """Set of IntentCategory values this plugin can handle."""
        ...

    @abstractmethod
    async def execute(self, parameters: dict[str, Any], raw_input: str) -> str:
        """Execute the action and return a human-readable response string."""
        ...

    def is_available(self) -> bool:
        """Override to check runtime prerequisites."""
        return True
