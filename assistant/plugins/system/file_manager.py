from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any

from assistant.llm.models import IntentCategory
from assistant.plugins.base import ActionPlugin


class FileManagerPlugin(ActionPlugin):
    @property
    def name(self) -> str:
        return "File Manager"

    @property
    def handled_intents(self) -> set[IntentCategory]:
        return {IntentCategory.FILE_OPERATION}

    def __init__(self, settings: Any) -> None:
        pass

    async def execute(self, parameters: dict[str, Any], raw_input: str) -> str:
        operation = parameters.get("operation", "").lower()
        path_str = parameters.get("path", "")
        destination = parameters.get("destination", "")

        if not path_str:
            return "No file path specified."

        path = Path(path_str).expanduser()

        if operation == "list":
            return self._list(path)
        elif operation == "read":
            return self._read(path)
        elif operation == "copy":
            return self._copy(path, destination)
        elif operation == "move":
            return self._move(path, destination)
        elif operation == "delete":
            return self._delete(path)
        else:
            # Default to list if the operation isn't clear
            if path.is_dir():
                return self._list(path)
            elif path.is_file():
                return self._read(path)
            else:
                return f"Path does not exist: {path}"

    def _list(self, path: Path) -> str:
        if not path.exists():
            return f"Path does not exist: {path}"
        if not path.is_dir():
            return f"Not a directory: {path}"

        try:
            entries = sorted(path.iterdir())
            if not entries:
                return f"{path} is empty."
            lines = []
            for e in entries[:50]:  # Limit output
                kind = "dir" if e.is_dir() else "file"
                size = ""
                if e.is_file():
                    size = f" ({self._human_size(e.stat().st_size)})"
                lines.append(f"  [{kind}] {e.name}{size}")
            result = f"Contents of {path}:\n" + "\n".join(lines)
            if len(entries) > 50:
                result += f"\n  ... and {len(entries) - 50} more"
            return result
        except PermissionError:
            return f"Permission denied: {path}"

    def _read(self, path: Path) -> str:
        if not path.exists():
            return f"File does not exist: {path}"
        if not path.is_file():
            return f"Not a file: {path}"
        try:
            text = path.read_text(errors="replace")
            if len(text) > 2000:
                text = text[:2000] + "\n... (truncated)"
            return f"Contents of {path}:\n{text}"
        except PermissionError:
            return f"Permission denied: {path}"

    def _copy(self, src: Path, dst_str: str) -> str:
        if not dst_str:
            return "No destination specified for copy."
        dst = Path(dst_str).expanduser()
        if not src.exists():
            return f"Source does not exist: {src}"
        try:
            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
            return f"Copied {src} -> {dst}"
        except Exception as e:
            return f"Copy failed: {e}"

    def _move(self, src: Path, dst_str: str) -> str:
        if not dst_str:
            return "No destination specified for move."
        dst = Path(dst_str).expanduser()
        if not src.exists():
            return f"Source does not exist: {src}"
        try:
            shutil.move(str(src), str(dst))
            return f"Moved {src} -> {dst}"
        except Exception as e:
            return f"Move failed: {e}"

    def _delete(self, path: Path) -> str:
        if not path.exists():
            return f"Path does not exist: {path}"
        try:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
            return f"Deleted {path}"
        except Exception as e:
            return f"Delete failed: {e}"

    @staticmethod
    def _human_size(size: int) -> str:
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024:
                return f"{size:.0f}{unit}" if unit == "B" else f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"
