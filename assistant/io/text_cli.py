from __future__ import annotations

import asyncio
import sys


class TextCLIChannel:
    def __init__(self, prompt: str = "You> ") -> None:
        self.prompt = prompt

    async def receive(self) -> str | None:
        loop = asyncio.get_event_loop()
        try:
            line = await loop.run_in_executor(None, lambda: input(self.prompt))
            return line
        except EOFError:
            return None

    async def send(self, message: str) -> None:
        print(f"\nAssistant> {message}\n", flush=True)
