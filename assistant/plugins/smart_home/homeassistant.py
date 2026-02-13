from __future__ import annotations

import asyncio
import json
import logging
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

from assistant.llm.models import IntentCategory
from assistant.plugins.base import ActionPlugin

log = logging.getLogger(__name__)


class HomeAssistantPlugin(ActionPlugin):
    @property
    def name(self) -> str:
        return "Home Assistant"

    @property
    def handled_intents(self) -> set[IntentCategory]:
        return {IntentCategory.SMART_HOME}

    def __init__(self, settings: Any) -> None:
        self.base_url = getattr(settings.homeassistant, "url", "").rstrip("/")
        self.token = getattr(settings.homeassistant, "token", "")
        self._available = bool(self.base_url and self.token)
        if not self._available:
            log.info("Home Assistant not configured (set homeassistant.url and homeassistant.token in config.yaml)")

    def is_available(self) -> bool:
        return self._available

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    async def execute(self, parameters: dict[str, Any], raw_input: str) -> str:
        entity_id = parameters.get("entity_id", "").strip()
        action = parameters.get("action", "").strip()

        if not entity_id or not action:
            # Try to list available entities if no specific command
            if not entity_id and not action:
                return await self._list_entities()
            return "Missing entity_id or action for smart home command."

        domain = entity_id.split(".")[0] if "." in entity_id else ""
        if not domain:
            return f"Invalid entity_id format: '{entity_id}'. Expected format: domain.name (e.g., light.living_room)"

        service = action  # e.g., "turn_on", "turn_off", "toggle"
        url = f"{self.base_url}/api/services/{domain}/{service}"

        payload_dict: dict[str, Any] = {"entity_id": entity_id}
        value = parameters.get("value")
        if value:
            # For things like brightness, temperature, etc.
            if domain == "light":
                try:
                    payload_dict["brightness_pct"] = int(value)
                except (ValueError, TypeError):
                    pass
            elif domain == "climate":
                try:
                    payload_dict["temperature"] = float(value)
                except (ValueError, TypeError):
                    pass

        return await self._call_api(url, payload_dict, action, entity_id)

    async def _call_api(
        self, url: str, payload: dict, action: str, entity_id: str
    ) -> str:
        loop = asyncio.get_event_loop()
        try:
            result = await loop.run_in_executor(
                None, lambda: self._post(url, payload)
            )
            return f"Done: {action} on {entity_id}"
        except URLError as e:
            return f"Home Assistant error: {e}"
        except Exception as e:
            return f"Smart home command failed: {e}"

    async def _list_entities(self) -> str:
        """List available entities from Home Assistant."""
        url = f"{self.base_url}/api/states"
        loop = asyncio.get_event_loop()
        try:
            data = await loop.run_in_executor(None, lambda: self._get(url))
            entities = json.loads(data)
            if not entities:
                return "No entities found in Home Assistant."

            # Group by domain
            domains: dict[str, list[str]] = {}
            for entity in entities:
                eid = entity.get("entity_id", "")
                domain = eid.split(".")[0]
                domains.setdefault(domain, []).append(eid)

            lines = ["Available Home Assistant entities:\n"]
            for domain, eids in sorted(domains.items()):
                lines.append(f"  {domain}: {len(eids)} entities")
                for eid in eids[:5]:
                    lines.append(f"    - {eid}")
                if len(eids) > 5:
                    lines.append(f"    ... and {len(eids) - 5} more")
            return "\n".join(lines)
        except Exception as e:
            return f"Could not list entities: {e}"

    def _post(self, url: str, payload: dict) -> str:
        req = Request(
            url,
            data=json.dumps(payload).encode(),
            headers=self._headers(),
            method="POST",
        )
        with urlopen(req, timeout=10) as resp:
            return resp.read().decode()

    def _get(self, url: str) -> str:
        req = Request(url, headers=self._headers(), method="GET")
        with urlopen(req, timeout=10) as resp:
            return resp.read().decode()
