from __future__ import annotations

import logging

from assistant.config.settings import RoutingSettings
from assistant.core.context import ConversationContext
from assistant.llm.claude_backend import ClaudeBackend
from assistant.llm.models import IntentCategory, IntentResult, RouteDecision
from assistant.llm.ollama_backend import OllamaBackend

log = logging.getLogger(__name__)

# Categories that are always handled by local plugins (they execute, not generate)
LOCAL_ACTION_CATEGORIES = {
    IntentCategory.OPEN_APP,
    IntentCategory.FILE_OPERATION,
    IntentCategory.SHELL_COMMAND,
    IntentCategory.WEB_SEARCH,
    IntentCategory.FETCH_URL,
    IntentCategory.WEATHER,
    IntentCategory.SMART_HOME,
    IntentCategory.SYSTEM_INFO,
}

GENERATION_SYSTEM_PROMPT = """\
You are a helpful personal assistant running on the user's local computer. \
Be concise and direct in your responses. If you don't know something, say so."""


class Router:
    def __init__(
        self,
        ollama_backend: OllamaBackend | None,
        claude_backend: ClaudeBackend | None,
        settings: RoutingSettings,
    ) -> None:
        self.ollama = ollama_backend
        self.claude = claude_backend
        self.settings = settings

    @property
    def ollama_available(self) -> bool:
        return self.ollama is not None

    @property
    def claude_available(self) -> bool:
        return self.claude is not None

    def decide(self, intent: IntentResult, user_input: str) -> RouteDecision:
        # Rule 1: Action categories -> always local plugin
        if intent.category in LOCAL_ACTION_CATEGORIES:
            return RouteDecision(use_claude=False, reason="Action handled by local plugin")

        # Rule 2: Claude unavailable -> always local
        if not self.claude_available:
            return RouteDecision(use_claude=False, reason="Claude unavailable, using local")

        # Rule 3: Ollama unavailable -> always Claude
        if not self.ollama_available:
            return RouteDecision(use_claude=True, reason="Ollama unavailable, using Claude")

        # Rule 4: Unknown intent -> escalate
        if intent.category == IntentCategory.UNKNOWN:
            return RouteDecision(use_claude=True, reason="Unknown intent, escalating")

        # Rule 5: Complex reasoning flagged by classifier
        if intent.requires_complex_reasoning:
            return RouteDecision(use_claude=True, reason="Complex reasoning required")

        # Rule 6: Low confidence
        if intent.confidence < self.settings.confidence_threshold:
            return RouteDecision(
                use_claude=True,
                reason=f"Low confidence ({intent.confidence:.2f})",
            )

        # Rule 7: Escalation keywords in raw input
        lowered = user_input.lower()
        for keyword in self.settings.escalation_keywords:
            if keyword in lowered:
                return RouteDecision(
                    use_claude=True, reason=f"Escalation keyword: '{keyword}'"
                )

        # Rule 8: Long input
        if len(user_input.split()) > self.settings.max_local_words:
            return RouteDecision(use_claude=True, reason="Long/complex input")

        # Default: handle locally
        return RouteDecision(use_claude=False, reason="Simple request, handled locally")

    async def generate_response(
        self,
        user_input: str,
        context: ConversationContext,
        use_claude: bool,
    ) -> str:
        """Generate a conversational response using the appropriate backend."""
        messages = context.to_messages_list()
        # Ensure the latest user message is included
        if not messages or messages[-1].get("content") != user_input:
            messages.append({"role": "user", "content": user_input})

        if use_claude and self.claude is not None:
            try:
                return await self.claude.chat_with_history(
                    system_prompt=GENERATION_SYSTEM_PROMPT,
                    messages=messages,
                )
            except Exception as e:
                log.error("Claude generation failed: %s", e)
                # Fall through to Ollama
                if self.ollama is not None:
                    log.info("Falling back to Ollama for generation")

        if self.ollama is not None:
            try:
                return await self.ollama.chat_with_history(
                    system_prompt=GENERATION_SYSTEM_PROMPT,
                    messages=messages,
                )
            except Exception as e:
                log.error("Ollama generation failed: %s", e)

        return "I'm sorry, no language model is available to answer that right now."
