from __future__ import annotations

import asyncio
from typing import Any

from assistant.llm.models import IntentCategory
from assistant.plugins.base import ActionPlugin

BLOCKED_PATTERNS = [
    "rm -rf /",
    "mkfs",
    "dd if=",
    ":(){",
    "fork bomb",
    "> /dev/sda",
    "chmod -R 777 /",
]


class ShellCommandPlugin(ActionPlugin):
    @property
    def name(self) -> str:
        return "Shell Command"

    @property
    def handled_intents(self) -> set[IntentCategory]:
        return {IntentCategory.SHELL_COMMAND}

    def __init__(self, settings: Any) -> None:
        self.timeout = getattr(settings.plugins, "shell_timeout", 30)
        self.require_confirmation = getattr(settings.plugins, "shell_confirm", True)

    async def execute(self, parameters: dict[str, Any], raw_input: str) -> str:
        command = parameters.get("command", "").strip()
        if not command:
            return "No command specified."

        # Safety check
        low = command.lower()
        for blocked in BLOCKED_PATTERNS:
            if blocked in low:
                return f"Blocked dangerous command pattern: '{blocked}'"

        if self.require_confirmation:
            return f"[Confirm] Run this command?\n  $ {command}\n(Shell confirmation is enabled. Set plugins.shell_confirm=false in config.yaml to auto-execute.)"

        return await self._run(command)

    async def _run(self, command: str) -> str:
        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=self.timeout
            )
        except asyncio.TimeoutError:
            proc.kill()
            return f"Command timed out after {self.timeout}s"

        output = stdout.decode().strip()
        errors = stderr.decode().strip()

        if proc.returncode != 0:
            return f"Command failed (exit {proc.returncode}):\n{errors or output}"

        return output or "(command completed with no output)"
