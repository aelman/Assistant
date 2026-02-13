from __future__ import annotations

from typing import Protocol


class LLMBackend(Protocol):
    async def chat(self, system_prompt: str, user_prompt: str, **kwargs: object) -> str:
        """Send a chat message and get a text response."""
        ...

    async def structured_chat(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: dict,
        **kwargs: object,
    ) -> str:
        """Send a chat message and get a JSON response conforming to schema."""
        ...
