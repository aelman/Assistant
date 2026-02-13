from __future__ import annotations

import json
import logging

from assistant.core.context import ConversationContext
from assistant.llm.claude_backend import ClaudeBackend
from assistant.llm.models import IntentCategory, IntentResult
from assistant.llm.ollama_backend import OllamaBackend

log = logging.getLogger(__name__)

INTENT_SYSTEM_PROMPT = """\
You are an intent classifier for a personal assistant. Given a user message, determine:
1. The intent category (one of: open_app, file_operation, shell_command, web_search, \
fetch_url, weather, smart_home, system_info, general_question, conversation, unknown)
2. Your confidence (0.0 to 1.0)
3. Extracted parameters as a flat dictionary
4. Whether this requires complex reasoning (multi-step logic, creative writing, \
code generation, detailed explanations)
5. A brief summary of what the user wants

Parameter extraction rules:
- open_app: {"app_name": "..."}
- file_operation: {"operation": "list|copy|move|delete|read", "path": "...", "destination": "..."}
- shell_command: {"command": "..."}
- web_search: {"query": "..."}
- fetch_url: {"url": "..."}
- weather: {"location": "..."}  (default to "current" if not specified)
- smart_home: {"entity_id": "...", "action": "turn_on|turn_off|toggle|set", "value": "..."}
- system_info: {"query": "time|date|uptime|hostname|disk|memory|battery|os"}
- general_question: {"topic": "..."}
- conversation: {}

Respond ONLY with the JSON object. No commentary."""

INTENT_USER_TEMPLATE = 'User message: "{user_input}"\nRecent context: {context_summary}'


class IntentClassifier:
    def __init__(
        self,
        ollama_backend: OllamaBackend | None,
        claude_backend: ClaudeBackend | None,
    ) -> None:
        self.ollama = ollama_backend
        self.claude = claude_backend

    async def classify(
        self, user_input: str, context: ConversationContext
    ) -> IntentResult:
        """Classify intent.

        Strategy: try fast keyword matching first. If keywords match with
        reasonable confidence, skip the LLM entirely for instant response.
        Only call Ollama/Claude for ambiguous inputs that keywords can't resolve.
        """
        # Fast path: keyword matching is instant
        keyword_result = self._keyword_fallback(user_input)
        if keyword_result.confidence >= 0.5:
            log.debug(
                "Keyword matched: %s (%.2f) — skipping LLM",
                keyword_result.category,
                keyword_result.confidence,
            )
            return keyword_result

        # Slow path: use LLM for ambiguous inputs
        prompt = INTENT_USER_TEMPLATE.format(
            user_input=user_input,
            context_summary=context.get_summary(last_n=3),
        )

        # Try Ollama first
        if self.ollama is not None:
            try:
                raw = await self.ollama.structured_chat(
                    system_prompt=INTENT_SYSTEM_PROMPT,
                    user_prompt=prompt,
                    response_schema=IntentResult.model_json_schema(),
                    temperature=0.0,
                )
                result = IntentResult.model_validate_json(raw)
                log.debug("Ollama classified: %s (%.2f)", result.category, result.confidence)
                return result
            except Exception as e:
                log.warning("Ollama classification failed: %s", e)

        # Try Claude
        if self.claude is not None:
            try:
                raw = await self.claude.structured_chat(
                    system_prompt=INTENT_SYSTEM_PROMPT,
                    user_prompt=prompt,
                    response_schema=IntentResult.model_json_schema(),
                )
                # Claude may wrap in markdown code fences — strip them
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    cleaned = "\n".join(cleaned.split("\n")[1:])
                if cleaned.endswith("```"):
                    cleaned = "\n".join(cleaned.split("\n")[:-1])
                result = IntentResult.model_validate_json(cleaned.strip())
                log.debug("Claude classified: %s (%.2f)", result.category, result.confidence)
                return result
            except Exception as e:
                log.warning("Claude classification failed: %s", e)

        # Return the low-confidence keyword result as last resort
        log.debug("Using keyword fallback (low confidence: %.2f)", keyword_result.confidence)
        return keyword_result

    def _keyword_fallback(self, user_input: str) -> IntentResult:
        """Crude keyword matching when no LLM is available."""
        low = user_input.lower()

        if any(w in low for w in ("open ", "launch ", "start ")):
            # Extract the last word as app name (crude)
            words = user_input.strip().split()
            app = words[-1] if len(words) > 1 else ""
            return IntentResult(
                category=IntentCategory.OPEN_APP,
                confidence=0.7,
                parameters={"app_name": app},
                requires_complex_reasoning=False,
                summary=f"Open application: {app}",
            )

        if any(w in low for w in ("search ", "google ", "look up ", "find online")):
            return IntentResult(
                category=IntentCategory.WEB_SEARCH,
                confidence=0.7,
                parameters={"query": user_input},
                requires_complex_reasoning=False,
                summary=f"Web search: {user_input}",
            )

        if any(w in low for w in ("weather", "temperature outside", "forecast")):
            return IntentResult(
                category=IntentCategory.WEATHER,
                confidence=0.7,
                parameters={"location": "current"},
                requires_complex_reasoning=False,
                summary="Check weather",
            )

        if any(w in low for w in ("turn on", "turn off", "switch", "lights", "thermostat")):
            return IntentResult(
                category=IntentCategory.SMART_HOME,
                confidence=0.3,
                parameters={"entity_id": "", "action": ""},
                requires_complex_reasoning=False,
                summary=f"Smart home: {user_input}",
            )

        if any(w in low for w in ("list files", "delete ", "move ", "copy ", "rename ")):
            return IntentResult(
                category=IntentCategory.FILE_OPERATION,
                confidence=0.4,
                parameters={"operation": "", "path": ""},
                requires_complex_reasoning=False,
                summary=f"File operation: {user_input}",
            )

        if any(w in low for w in ("run ", "execute ", "sudo ")):
            return IntentResult(
                category=IntentCategory.SHELL_COMMAND,
                confidence=0.4,
                parameters={"command": user_input},
                requires_complex_reasoning=False,
                summary=f"Shell command: {user_input}",
            )

        if any(w in low for w in (
            "what time", "current time", "what's the time", "whats the time",
            "the time", "time is it",
            "what date", "what's the date", "whats the date", "current date",
            "today's date", "todays date", "today is",
            "what day", "what's the day", "day is it",
            "uptime", "hostname", "disk space", "free space", "how much space",
            "memory usage", "ram usage", "how much memory", "how much ram",
            "battery", "os version",
        )):
            # Guess the most relevant query type
            query = "time"
            if any(w in low for w in ("date", "day", "today")):
                query = "date"
            elif "uptime" in low:
                query = "uptime"
            elif "host" in low:
                query = "hostname"
            elif "disk" in low or "free space" in low:
                query = "disk"
            elif "memory" in low or "ram" in low:
                query = "memory"
            elif "battery" in low:
                query = "battery"
            elif "os" in low or "version" in low:
                query = "os"
            return IntentResult(
                category=IntentCategory.SYSTEM_INFO,
                confidence=0.8,
                parameters={"query": query},
                requires_complex_reasoning=False,
                summary=f"System info: {query}",
            )

        # Default: general question, probably needs Claude
        return IntentResult(
            category=IntentCategory.GENERAL_QUESTION,
            confidence=0.3,
            parameters={"topic": user_input},
            requires_complex_reasoning=True,
            summary=user_input,
        )
