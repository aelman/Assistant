from __future__ import annotations

import asyncio
import html
import re
from typing import Any
from urllib.request import Request, urlopen

from assistant.llm.models import IntentCategory
from assistant.plugins.base import ActionPlugin

USER_AGENT = "Mozilla/5.0 (compatible; Assistant/0.1)"


class FetchURLPlugin(ActionPlugin):
    @property
    def name(self) -> str:
        return "Fetch URL"

    @property
    def handled_intents(self) -> set[IntentCategory]:
        return {IntentCategory.FETCH_URL}

    def __init__(self, settings: Any) -> None:
        pass

    async def execute(self, parameters: dict[str, Any], raw_input: str) -> str:
        url = parameters.get("url", "").strip()
        if not url:
            return "No URL specified."
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        try:
            loop = asyncio.get_event_loop()
            content = await loop.run_in_executor(None, lambda: self._fetch(url))
            return content
        except Exception as e:
            return f"Failed to fetch {url}: {e}"

    def _fetch(self, url: str) -> str:
        req = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=15) as resp:
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read(100_000)  # Limit to 100KB
            text = raw.decode("utf-8", errors="replace")

        if "html" in content_type.lower():
            text = self._html_to_text(text)

        # Truncate for display
        if len(text) > 3000:
            text = text[:3000] + "\n... (truncated)"

        return f"Content from {url}:\n\n{text}"

    @staticmethod
    def _html_to_text(raw_html: str) -> str:
        """Very basic HTML to text conversion."""
        # Remove script and style blocks
        text = re.sub(r"<script[^>]*>.*?</script>", "", raw_html, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
        # Replace block elements with newlines
        text = re.sub(r"<(?:p|div|br|h[1-6]|li|tr)[^>]*>", "\n", text, flags=re.IGNORECASE)
        # Strip remaining tags
        text = re.sub(r"<[^>]+>", "", text)
        # Decode entities
        text = html.unescape(text)
        # Collapse whitespace
        lines = [line.strip() for line in text.splitlines()]
        lines = [l for l in lines if l]
        return "\n".join(lines)
