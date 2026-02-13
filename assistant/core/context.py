from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Message:
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = field(default_factory=datetime.now)


class ConversationContext:
    def __init__(self, max_turns: int = 10) -> None:
        self.max_turns = max_turns
        self.messages: list[Message] = []

    def add_user_message(self, content: str) -> None:
        self.messages.append(Message(role="user", content=content))
        self._trim()

    def add_assistant_message(self, content: str) -> None:
        self.messages.append(Message(role="assistant", content=content))
        self._trim()

    def get_summary(self, last_n: int = 3) -> str:
        """Return last N exchanges as a compact string for the intent classifier."""
        recent = self.messages[-(last_n * 2) :]
        if not recent:
            return "(no prior context)"
        lines = [f"{m.role}: {m.content[:100]}" for m in recent]
        return "\n".join(lines)

    def to_messages_list(self) -> list[dict[str, str]]:
        """For passing to LLM chat APIs."""
        return [{"role": m.role, "content": m.content} for m in self.messages]

    def _trim(self) -> None:
        max_messages = self.max_turns * 2
        if len(self.messages) > max_messages:
            self.messages = self.messages[-max_messages:]
