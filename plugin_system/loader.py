from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import sys
from pathlib import Path
from typing import Any, Iterable, List, Set

from .config import PluginConfig
from .contracts import Plugin, PluginSpec, PluginStatus


class PluginLoadError(Exception):
    pass


def module_id_from_path(path: Path) -> str:
    return path.stem


def iter_plugin_files(plugin_dir: Path) -> Iterable[Path]:
    if not plugin_dir.exists():
        return []
    return sorted(
        path
        for path in plugin_dir.glob("*.py")
        if path.is_file() and not path.name.startswith("_")
    )


def load_plugin_from_file(path: Path) -> Plugin:
    path = path.resolve()
    if not path.exists():
        raise PluginLoadError(f"Plugin file does not exist: {path}")

    digest = hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:12]
    module_name = f"_runtime_plugins.{path.stem}_{digest}"
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise PluginLoadError(f"Cannot create module spec for {path}")

    module = importlib.util.module_from_spec(spec)
    previous_module = sys.modules.get(module_name)
    sys.modules[module_name] = module
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            spec.loader.exec_module(module)
    except Exception as exc:
        raise PluginLoadError(f"Plugin import failed: {type(exc).__name__}: {exc}") from exc
    finally:
        if previous_module is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = previous_module

    plugin = getattr(module, "plugin", None)
    validate_plugin(plugin, path)
    return plugin


def validate_plugin(plugin: Any, path: Path) -> None:
    if plugin is None:
        raise PluginLoadError(f"{path.name} must expose a module variable named plugin.")

    name = getattr(plugin, "name", None)
    version = getattr(plugin, "version", None)
    run = getattr(plugin, "run", None)

    if not isinstance(name, str) or not name.strip():
        raise PluginLoadError(f"{path.name} plugin.name must be a non-empty string.")
    if not isinstance(version, str) or not version.strip():
        raise PluginLoadError(f"{path.name} plugin.version must be a non-empty string.")
    if not callable(run):
        raise PluginLoadError(f"{path.name} plugin.run(data) must be callable.")


class PluginLoader:
    def __init__(self, plugin_dir: Path) -> None:
        self.plugin_dir = plugin_dir

    def discover(self, config: PluginConfig) -> List[PluginSpec]:
        specs: List[PluginSpec] = []
        seen_names: Set[str] = set()

        for path in iter_plugin_files(self.plugin_dir):
            module_id = module_id_from_path(path)
            modified_at = path.stat().st_mtime

            try:
                plugin = load_plugin_from_file(path)
                name = plugin.name.strip()
                version = plugin.version.strip()
                if name in seen_names:
                    raise PluginLoadError(f"Duplicate plugin name: {name}")
                seen_names.add(name)
                status = PluginStatus.DISABLED if config.is_disabled(name, module_id) else PluginStatus.ENABLED
                error = None
            except Exception as exc:
                name = module_id
                version = "unknown"
                status = PluginStatus.DISABLED if config.is_disabled(module_id, module_id) else PluginStatus.ERROR
                error = str(exc)

            specs.append(
                PluginSpec(
                    module=module_id,
                    path=path.resolve(),
                    name=name,
                    version=version,
                    status=status,
                    error=error,
                    modified_at=modified_at,
                )
            )

        return sorted(specs, key=lambda item: item.name)
