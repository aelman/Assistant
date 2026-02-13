from __future__ import annotations

import os
import platform
import shutil
from datetime import datetime
from typing import Any

from assistant.llm.models import IntentCategory
from assistant.plugins.base import ActionPlugin


class SystemInfoPlugin(ActionPlugin):
    @property
    def name(self) -> str:
        return "System Info"

    @property
    def handled_intents(self) -> set[IntentCategory]:
        return {IntentCategory.SYSTEM_INFO}

    def __init__(self, settings: Any) -> None:
        pass

    async def execute(self, parameters: dict[str, Any], raw_input: str) -> str:
        query = parameters.get("query", "time").lower()

        handlers = {
            "time": self._time,
            "date": self._date,
            "uptime": self._uptime,
            "hostname": self._hostname,
            "disk": self._disk,
            "memory": self._memory,
            "battery": self._battery,
            "os": self._os,
        }

        handler = handlers.get(query, self._time)
        return handler()

    @staticmethod
    def _time() -> str:
        now = datetime.now()
        return f"It's {now.strftime('%I:%M %p')}."

    @staticmethod
    def _date() -> str:
        now = datetime.now()
        return f"Today is {now.strftime('%A, %B %d, %Y')}."

    @staticmethod
    def _uptime() -> str:
        try:
            with open("/proc/uptime") as f:
                seconds = float(f.read().split()[0])
            days = int(seconds // 86400)
            hours = int((seconds % 86400) // 3600)
            mins = int((seconds % 3600) // 60)
            parts = []
            if days:
                parts.append(f"{days}d")
            if hours:
                parts.append(f"{hours}h")
            parts.append(f"{mins}m")
            return f"System uptime: {' '.join(parts)}"
        except Exception:
            return "Could not read uptime."

    @staticmethod
    def _hostname() -> str:
        return f"Hostname: {platform.node()}"

    @staticmethod
    def _disk() -> str:
        usage = shutil.disk_usage(os.path.expanduser("~"))
        total_gb = usage.total / (1024**3)
        free_gb = usage.free / (1024**3)
        used_pct = (usage.used / usage.total) * 100
        return f"Disk: {free_gb:.1f} GB free of {total_gb:.1f} GB ({used_pct:.0f}% used)"

    @staticmethod
    def _memory() -> str:
        try:
            with open("/proc/meminfo") as f:
                lines = f.readlines()
            info = {}
            for line in lines:
                parts = line.split(":")
                if len(parts) == 2:
                    key = parts[0].strip()
                    val = parts[1].strip().split()[0]  # kB value
                    info[key] = int(val)
            total = info.get("MemTotal", 0) / (1024**2)
            avail = info.get("MemAvailable", 0) / (1024**2)
            used = total - avail
            return f"Memory: {used:.1f} GB used, {avail:.1f} GB available ({total:.1f} GB total)"
        except Exception:
            return "Could not read memory info."

    @staticmethod
    def _battery() -> str:
        bat_path = "/sys/class/power_supply/BAT0"
        try:
            with open(f"{bat_path}/capacity") as f:
                pct = f.read().strip()
            with open(f"{bat_path}/status") as f:
                status = f.read().strip()
            return f"Battery: {pct}% ({status})"
        except FileNotFoundError:
            return "No battery detected."
        except Exception:
            return "Could not read battery info."

    @staticmethod
    def _os() -> str:
        return f"{platform.system()} {platform.release()} ({platform.machine()})"
