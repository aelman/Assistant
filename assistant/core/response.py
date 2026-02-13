from __future__ import annotations


class ResponseFormatter:
    """Format raw responses for display. Extensible for future voice output."""

    def format(self, raw_response: str) -> str:
        if not raw_response:
            return "(no response)"

        # Strip excessive whitespace
        lines = raw_response.strip().splitlines()
        cleaned = "\n".join(line.rstrip() for line in lines)

        # Truncate extremely long responses for CLI readability
        max_chars = 4000
        if len(cleaned) > max_chars:
            cleaned = cleaned[:max_chars] + "\n... (truncated)"

        return cleaned
