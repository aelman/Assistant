from __future__ import annotations

import asyncio
import shutil
from typing import Any

from assistant.llm.models import IntentCategory
from assistant.plugins.base import ActionPlugin

# Common app name -> command mappings for Linux
APP_ALIASES: dict[str, str] = {
    "browser": "xdg-open http://",
    "firefox": "firefox",
    "chrome": "google-chrome",
    "chromium": "chromium-browser",
    "terminal": "x-terminal-emulator",
    "files": "xdg-open ~",
    "nautilus": "nautilus",
    "thunar": "thunar",
    "calculator": "gnome-calculator",
    "text editor": "xdg-open",
    "gedit": "gedit",
    "code": "code",
    "vscode": "code",
    "settings": "gnome-control-center",
    "spotify": "spotify",
    "vlc": "vlc",
    "gimp": "gimp",
}


class OpenAppPlugin(ActionPlugin):
    @property
    def name(self) -> str:
        return "Open Application"

    @property
    def handled_intents(self) -> set[IntentCategory]:
        return {IntentCategory.OPEN_APP}

    def __init__(self, settings: Any) -> None:
        pass

    async def execute(self, parameters: dict[str, Any], raw_input: str) -> str:
        app_name = parameters.get("app_name", "").strip().lower()
        if not app_name:
            return "No application name specified."

        # Check aliases first
        command = APP_ALIASES.get(app_name)

        if command is None:
            # Try the app name directly as a command
            if shutil.which(app_name):
                command = app_name
            else:
                # Try xdg-open as a fallback
                command = f"xdg-open {app_name}"

        try:
            proc = await asyncio.create_subprocess_shell(
                f"nohup {command} &>/dev/null &",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()
            return f"Opened {app_name}."
        except Exception as e:
            return f"Failed to open {app_name}: {e}"
