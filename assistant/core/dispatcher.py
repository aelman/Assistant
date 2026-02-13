from __future__ import annotations

import logging

from assistant.core.context import ConversationContext
from assistant.llm.models import IntentCategory, IntentResult
from assistant.plugins.base import ActionPlugin

log = logging.getLogger(__name__)


class ActionDispatcher:
    def __init__(self, plugins: dict[IntentCategory, ActionPlugin]) -> None:
        self.plugins = plugins

    async def dispatch(
        self,
        intent: IntentResult,
        raw_input: str,
        context: ConversationContext,
    ) -> str | None:
        """
        Dispatch to the appropriate plugin. Returns the plugin's response string,
        or None if no plugin handles this intent (caller should fall back to generation).
        """
        plugin = self.plugins.get(intent.category)
        if plugin is None:
            log.debug("No plugin for intent %s", intent.category)
            return None

        if not plugin.is_available():
            return f"The '{plugin.name}' capability is currently unavailable."

        try:
            result = await plugin.execute(intent.parameters, raw_input)
            return result
        except Exception as e:
            log.error("Plugin %s failed: %s", plugin.name, e)
            return f"Error executing {plugin.name}: {e}"
