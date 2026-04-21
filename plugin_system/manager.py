from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Optional

from .config import PluginConfig
from .contracts import JSONDict, PluginExecutionResult, PluginSpec, PluginStatus
from .loader import PluginLoader
from .runtime import SubprocessPluginRunner


class PluginManager:
    def __init__(
        self,
        plugin_dir: Path,
        config_path: Path,
        runner: Optional[SubprocessPluginRunner] = None,
    ) -> None:
        self.plugin_dir = plugin_dir
        self.config_path = config_path
        self.loader = PluginLoader(plugin_dir)
        self.runner = runner or SubprocessPluginRunner()
        self.config = PluginConfig.load(config_path)
        self._plugins: List[PluginSpec] = []
        self.reload()

    def reload(self) -> List[PluginSpec]:
        self.config = PluginConfig.load(self.config_path)
        self._plugins = self.loader.discover(self.config)
        return list(self._plugins)

    def list_plugins(self) -> List[JSONDict]:
        return [plugin.to_dict() for plugin in self.reload()]

    def enable(self, plugin_name: str) -> None:
        self.config.enable_any(self._aliases_for(plugin_name))
        self.config.save(self.config_path)
        self.reload()

    def disable(self, plugin_name: str) -> None:
        aliases = self._aliases_for(plugin_name)
        self.config.disable(aliases[0])
        self.config.save(self.config_path)
        self.reload()

    def execute(
        self,
        data: JSONDict,
        timeout_seconds: Optional[float] = None,
        max_workers: Optional[int] = None,
    ) -> JSONDict:
        plugins = self.reload()
        enabled_plugins = [plugin for plugin in plugins if plugin.status == PluginStatus.ENABLED]
        skipped_plugins = [plugin for plugin in plugins if plugin.status != PluginStatus.ENABLED]
        runtime_timeout = timeout_seconds or self.config.timeout_seconds
        runtime_max_workers = max_workers or self.config.max_workers

        results: List[PluginExecutionResult] = []
        if enabled_plugins:
            worker_count = min(len(enabled_plugins), runtime_max_workers)
            with ThreadPoolExecutor(max_workers=worker_count) as executor:
                futures = {
                    executor.submit(self.runner.run, plugin, data, runtime_timeout): plugin
                    for plugin in enabled_plugins
                }
                for future in as_completed(futures):
                    plugin = futures[future]
                    try:
                        results.append(future.result())
                    except Exception as exc:
                        results.append(
                            PluginExecutionResult(
                                name=plugin.name,
                                version=plugin.version,
                                status="failed",
                                ok=False,
                                error=f"manager error: {type(exc).__name__}: {exc}",
                            )
                        )

        results = sorted(results, key=lambda item: item.name)
        succeeded = sum(1 for item in results if item.ok)
        failed = len(results) - succeeded

        return {
            "summary": {
                "loaded_plugins": len(plugins),
                "enabled_plugins": len(enabled_plugins),
                "skipped_plugins": len(skipped_plugins),
                "succeeded": succeeded,
                "failed": failed,
                "timeout_seconds": runtime_timeout,
                "max_workers": runtime_max_workers,
            },
            "results": [item.to_dict() for item in results],
            "skipped": [plugin.to_dict() for plugin in skipped_plugins],
        }

    def _aliases_for(self, plugin_name: str) -> List[str]:
        aliases = [plugin_name]
        for plugin in self.reload():
            if plugin.name == plugin_name or plugin.module == plugin_name:
                return [plugin.name, plugin.module]
        return aliases
