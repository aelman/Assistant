from __future__ import annotations

import asyncio
import json
from typing import Any
from urllib.request import urlopen

from assistant.llm.models import IntentCategory
from assistant.plugins.base import ActionPlugin


class WeatherPlugin(ActionPlugin):
    @property
    def name(self) -> str:
        return "Weather"

    @property
    def handled_intents(self) -> set[IntentCategory]:
        return {IntentCategory.WEATHER}

    def __init__(self, settings: Any) -> None:
        self.default_location = getattr(
            settings.plugins, "weather_default_location", "auto"
        )

    async def execute(self, parameters: dict[str, Any], raw_input: str) -> str:
        location = parameters.get("location", self.default_location)
        if location in ("current", "auto", ""):
            location = self.default_location
        if location == "auto":
            location = ""  # wttr.in auto-detects from IP

        url = f"https://wttr.in/{location}?format=j1"
        try:
            loop = asyncio.get_event_loop()
            response_bytes = await loop.run_in_executor(
                None, lambda: urlopen(url, timeout=10).read()
            )
            data = json.loads(response_bytes.decode())
            current = data["current_condition"][0]
            desc = current["weatherDesc"][0]["value"]
            temp_c = current["temp_C"]
            feels = current["FeelsLikeC"]
            humidity = current["humidity"]
            wind = current["windspeedKmph"]

            area = data.get("nearest_area", [{}])[0]
            area_name = area.get("areaName", [{}])[0].get("value", location or "your location")

            return (
                f"Weather in {area_name}: {desc}, {temp_c}\u00b0C "
                f"(feels like {feels}\u00b0C), "
                f"humidity {humidity}%, wind {wind} km/h"
            )
        except Exception as e:
            return f"Could not fetch weather: {e}"
