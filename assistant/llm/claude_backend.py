from __future__ import annotations

import json
import logging
from typing import Any

from assistant.config.settings import ClaudeSettings

log = logging.getLogger(__name__)


class ClaudeBackend:
    def __init__(self, client: Any, model: str) -> None:
        self.client = client
        self.model = model

    @classmethod
    def try_connect(cls, settings: ClaudeSettings) -> ClaudeBackend | None:
        """Return None if no API key is configured."""
        if not settings.api_key:
            log.info("No Claude API key configured")
            return None
        try:
            from anthropic import AsyncAnthropic

            client = AsyncAnthropic(api_key=settings.api_key)
            log.info("Claude backend initialized (model: %s)", settings.model)
            return cls(client=client, model=settings.model)
        except Exception as e:
            log.warning("Claude backend unavailable: %s", e)
            return None

    async def chat(self, system_prompt: str, user_prompt: str, **kwargs: object) -> str:
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=int(kwargs.get("max_tokens", 1024)),
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return response.content[0].text

    async def chat_with_history(
        self, system_prompt: str, messages: list[dict[str, str]], **kwargs: object
    ) -> str:
        """Chat with full conversation history."""
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=int(kwargs.get("max_tokens", 1024)),
            system=system_prompt,
            messages=messages,
        )
        return response.content[0].text

    async def structured_chat(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: dict,
        **kwargs: object,
    ) -> str:
        """Claude doesn't have native JSON schema enforcement, so we prompt for it."""
        enhanced_prompt = (
            f"{user_prompt}\n\n"
            f"You MUST respond with a JSON object matching this schema:\n"
            f"{json.dumps(response_schema, indent=2)}\n"
            f"Respond with ONLY the JSON. No markdown, no commentary."
        )
        return await self.chat(system_prompt, enhanced_prompt, **kwargs)
