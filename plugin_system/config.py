from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List


DEFAULT_TIMEOUT_SECONDS = 2.0
DEFAULT_MAX_WORKERS = 4


@dataclass
class PluginConfig:
    disabled_plugins: List[str] = field(default_factory=list)
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    max_workers: int = DEFAULT_MAX_WORKERS

    @classmethod
    def load(cls, path: Path) -> "PluginConfig":
        if not path.exists():
            return cls()

        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid config JSON: {path}") from exc

        disabled_plugins = raw.get("disabled_plugins", [])
        if not isinstance(disabled_plugins, list):
            raise ValueError("Config field disabled_plugins must be a list.")

        return cls(
            disabled_plugins=sorted(str(name) for name in disabled_plugins),
            timeout_seconds=_positive_float(raw.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS), DEFAULT_TIMEOUT_SECONDS),
            max_workers=_positive_int(raw.get("max_workers", DEFAULT_MAX_WORKERS), DEFAULT_MAX_WORKERS),
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "disabled_plugins": sorted(set(self.disabled_plugins)),
            "timeout_seconds": self.timeout_seconds,
            "max_workers": self.max_workers,
        }

    def is_disabled(self, plugin_name: str, module_id: str) -> bool:
        disabled = set(self.disabled_plugins)
        return plugin_name in disabled or module_id in disabled

    def enable(self, plugin_name: str) -> None:
        self.disabled_plugins = sorted(name for name in set(self.disabled_plugins) if name != plugin_name)

    def enable_any(self, plugin_names: List[str]) -> None:
        enabled = set(plugin_names)
        self.disabled_plugins = sorted(name for name in set(self.disabled_plugins) if name not in enabled)

    def disable(self, plugin_name: str) -> None:
        names = set(self.disabled_plugins)
        names.add(plugin_name)
        self.disabled_plugins = sorted(names)


def _positive_float(value: Any, default: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    return parsed if parsed > 0 else default


def _positive_int(value: Any, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return parsed if parsed > 0 else default
