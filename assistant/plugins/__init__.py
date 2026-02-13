from __future__ import annotations

import importlib
import logging
import pkgutil
from pathlib import Path
from typing import Any

from assistant.llm.models import IntentCategory
from assistant.plugins.base import ActionPlugin

log = logging.getLogger(__name__)


def load_all_plugins(settings: Any) -> dict[IntentCategory, ActionPlugin]:
    """
    Auto-discover and instantiate all ActionPlugin subclasses from sub-packages.
    Returns a mapping from IntentCategory -> plugin instance.
    """
    registry: dict[IntentCategory, ActionPlugin] = {}
    package_dir = Path(__file__).parent

    for subpkg in ("system", "web", "smart_home"):
        subpkg_path = package_dir / subpkg
        if not subpkg_path.exists():
            continue

        for _importer, modname, _ispkg in pkgutil.iter_modules([str(subpkg_path)]):
            try:
                module = importlib.import_module(
                    f"assistant.plugins.{subpkg}.{modname}"
                )
            except Exception as e:
                log.warning("Failed to import plugin module %s.%s: %s", subpkg, modname, e)
                continue

            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (
                    isinstance(attr, type)
                    and issubclass(attr, ActionPlugin)
                    and attr is not ActionPlugin
                ):
                    try:
                        instance = attr(settings=settings)
                        if instance.is_available():
                            for intent in instance.handled_intents:
                                registry[intent] = instance
                                log.info(
                                    "Loaded plugin '%s' for intent '%s'",
                                    instance.name,
                                    intent.value,
                                )
                        else:
                            log.info("Plugin '%s' not available, skipping", attr_name)
                    except Exception as e:
                        log.warning("Could not instantiate plugin %s: %s", attr_name, e)

    return registry
