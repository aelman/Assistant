from __future__ import annotations

from typing import Protocol


class IOChannel(Protocol):
    """Abstract I/O channel. Swap TextCLI for VoiceChannel later."""

    async def receive(self) -> str | None:
        """Get input from user. Return None on EOF/disconnect."""
        ...

    async def send(self, message: str) -> None:
        """Send output to user."""
        ...
