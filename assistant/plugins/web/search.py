from __future__ import annotations

import asyncio
import logging
from typing import Any

from assistant.llm.models import IntentCategory
from assistant.plugins.base import ActionPlugin

log = logging.getLogger(__name__)


class WebSearchPlugin(ActionPlugin):
    @property
    def name(self) -> str:
        return "Web Search"

    @property
    def handled_intents(self) -> set[IntentCategory]:
        return {IntentCategory.WEB_SEARCH}

    def __init__(self, settings: Any) -> None:
        self._available = True
        try:
            from duckduckgo_search import DDGS
        except ImportError:
            log.warning("duckduckgo-search not installed, web search disabled")
            self._available = False

    def is_available(self) -> bool:
        return self._available

    async def execute(self, parameters: dict[str, Any], raw_input: str) -> str:
        query = parameters.get("query", "").strip()
        if not query:
            return "No search query specified."

        try:
            from duckduckgo_search import DDGS

            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, lambda: self._search(query))

            if not results:
                return f"No results found for: {query}"

            lines = [f"Search results for '{query}':\n"]
            for i, r in enumerate(results[:5], 1):
                title = r.get("title", "")
                href = r.get("href", "")
                body = r.get("body", "")
                lines.append(f"{i}. {title}")
                if body:
                    lines.append(f"   {body[:150]}")
                if href:
                    lines.append(f"   {href}")
                lines.append("")

            return "\n".join(lines)
        except Exception as e:
            return f"Search failed: {e}"

    def _search(self, query: str) -> list[dict]:
        from duckduckgo_search import DDGS

        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=5))
