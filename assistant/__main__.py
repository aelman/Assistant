from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from assistant.config.settings import load_settings
from assistant.core.dispatcher import ActionDispatcher
from assistant.core.intent import IntentClassifier
from assistant.core.loop import AssistantLoop
from assistant.core.response import ResponseFormatter
from assistant.core.router import Router
from assistant.io.text_cli import TextCLIChannel
from assistant.llm.claude_backend import ClaudeBackend
from assistant.llm.ollama_backend import OllamaBackend
from assistant.plugins import load_all_plugins


def main() -> None:
    parser = argparse.ArgumentParser(description="Personal Assistant")
    parser.add_argument("--debug", action="store_true", help="Show intent/routing debug info")
    args = parser.parse_args()

    # Load settings
    settings = load_settings()
    if args.debug:
        settings.debug = True

    # Configure logging
    level = logging.DEBUG if settings.debug else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    # Initialize I/O
    io_channel = TextCLIChannel(prompt=settings.cli_prompt)

    # Initialize LLM backends (graceful degradation)
    ollama = OllamaBackend.try_connect(settings.ollama)
    claude = ClaudeBackend.try_connect(settings.claude)

    if ollama is None and claude is None:
        print(
            "WARNING: No LLM backend available.\n"
            "  - Install and start Ollama: curl -fsSL https://ollama.com/install.sh | sh\n"
            "  - Or set ANTHROPIC_API_KEY for Claude API access.\n"
            "  Running with keyword-only classification (limited).\n"
        )

    # Build core components
    classifier = IntentClassifier(ollama_backend=ollama, claude_backend=claude)
    router = Router(
        ollama_backend=ollama,
        claude_backend=claude,
        settings=settings.routing,
    )
    plugins = load_all_plugins(settings)
    dispatcher = ActionDispatcher(plugins=plugins)
    formatter = ResponseFormatter()

    loop = AssistantLoop(
        io_channel=io_channel,
        classifier=classifier,
        router=router,
        dispatcher=dispatcher,
        formatter=formatter,
        settings=settings,
    )

    try:
        asyncio.run(loop.run())
    except KeyboardInterrupt:
        print("\nGoodbye.")
        sys.exit(0)


if __name__ == "__main__":
    main()
