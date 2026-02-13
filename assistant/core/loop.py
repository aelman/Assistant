from __future__ import annotations

import logging

from assistant.config.settings import Settings
from assistant.core.context import ConversationContext
from assistant.core.dispatcher import ActionDispatcher
from assistant.core.intent import IntentClassifier
from assistant.core.response import ResponseFormatter
from assistant.core.router import Router
from assistant.io.base import IOChannel
from assistant.llm.models import IntentCategory

log = logging.getLogger(__name__)

# Intents that are pure actions (not generation)
ACTION_INTENTS = {
    IntentCategory.OPEN_APP,
    IntentCategory.FILE_OPERATION,
    IntentCategory.SHELL_COMMAND,
    IntentCategory.WEB_SEARCH,
    IntentCategory.FETCH_URL,
    IntentCategory.WEATHER,
    IntentCategory.SMART_HOME,
    IntentCategory.SYSTEM_INFO,
}


class AssistantLoop:
    def __init__(
        self,
        io_channel: IOChannel,
        classifier: IntentClassifier,
        router: Router,
        dispatcher: ActionDispatcher,
        formatter: ResponseFormatter,
        settings: Settings,
    ) -> None:
        self.io = io_channel
        self.classifier = classifier
        self.router = router
        self.dispatcher = dispatcher
        self.formatter = formatter
        self.settings = settings
        self.context = ConversationContext(max_turns=settings.max_context_turns)
        self.running = False

    async def run(self) -> None:
        self.running = True
        await self.io.send("Assistant ready. Type 'quit' to exit.")

        while self.running:
            try:
                user_input = await self.io.receive()
                if user_input is None or user_input.strip().lower() in ("quit", "exit", "q"):
                    await self.io.send("Goodbye.")
                    self.running = False
                    break

                user_input = user_input.strip()
                if not user_input:
                    continue

                self.context.add_user_message(user_input)

                # Step 1: Classify intent
                intent = await self.classifier.classify(user_input, self.context)

                if self.settings.debug:
                    await self.io.send(
                        f"[DEBUG] Intent: {intent.category.value} "
                        f"(confidence={intent.confidence:.2f}, "
                        f"complex={intent.requires_complex_reasoning})\n"
                        f"[DEBUG] Params: {intent.parameters}"
                    )

                # Step 2: Route
                route = self.router.decide(intent, user_input)

                if self.settings.debug:
                    backend = "Claude" if route.use_claude else "Local"
                    await self.io.send(f"[DEBUG] Route: {backend} ({route.reason})")

                # Step 3: Execute
                raw_response: str | None = None

                if intent.category in ACTION_INTENTS:
                    # Try plugin first
                    raw_response = await self.dispatcher.dispatch(
                        intent, user_input, self.context
                    )

                if raw_response is None:
                    # No plugin handled it (or not an action intent) -> generate response
                    raw_response = await self.router.generate_response(
                        user_input, self.context, use_claude=route.use_claude
                    )

                # Step 4: Format and deliver
                formatted = self.formatter.format(raw_response)
                await self.io.send(formatted)
                self.context.add_assistant_message(formatted)

            except KeyboardInterrupt:
                await self.io.send("\nInterrupted. Goodbye.")
                self.running = False
            except Exception as e:
                log.exception("Unexpected error in main loop")
                await self.io.send(f"Error: {e}")
