from __future__ import annotations

import asyncio
import logging
from typing import Any

from assistant.config.settings import OllamaSettings

log = logging.getLogger(__name__)

CLASSIFY_TIMEOUT = 30  # seconds for intent classification
GENERATE_TIMEOUT = 120  # seconds for response generation


class OllamaBackend:
    def __init__(self, client: Any, model: str) -> None:
        self.client = client
        self.model = model

    @classmethod
    def try_connect(cls, settings: OllamaSettings) -> OllamaBackend | None:
        """Try to connect to Ollama. Return None if it's not running."""
        try:
            from ollama import AsyncClient, Client

            sync_client = Client(host=settings.host)
            sync_client.list()  # Ping to verify connectivity
            async_client = AsyncClient(host=settings.host)
            log.info("Connected to Ollama at %s (model: %s)", settings.host, settings.model)
            return cls(client=async_client, model=settings.model)
        except Exception as e:
            log.warning("Ollama unavailable: %s", e)
            return None

    async def chat(self, system_prompt: str, user_prompt: str, **kwargs: object) -> str:
        timeout = float(kwargs.get("timeout", GENERATE_TIMEOUT))
        coro = self.client.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            options={"temperature": kwargs.get("temperature", 0.7)},
        )
        response = await asyncio.wait_for(coro, timeout=timeout)
        return response.message.content

    async def chat_with_history(
        self, system_prompt: str, messages: list[dict[str, str]], **kwargs: object
    ) -> str:
        """Chat with full conversation history."""
        timeout = float(kwargs.get("timeout", GENERATE_TIMEOUT))
        all_messages = [{"role": "system", "content": system_prompt}] + messages
        coro = self.client.chat(
            model=self.model,
            messages=all_messages,
            options={"temperature": kwargs.get("temperature", 0.7)},
        )
        response = await asyncio.wait_for(coro, timeout=timeout)
        return response.message.content

    async def structured_chat(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: dict,
        **kwargs: object,
    ) -> str:
        """Use Ollama's native structured output to force JSON schema conformance."""
        timeout = float(kwargs.get("timeout", CLASSIFY_TIMEOUT))
        coro = self.client.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            format=response_schema,
            options={"temperature": kwargs.get("temperature", 0.0)},
        )
        response = await asyncio.wait_for(coro, timeout=timeout)
        return response.message.content
