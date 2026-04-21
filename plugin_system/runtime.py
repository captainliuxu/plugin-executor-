from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

from .contracts import JSONDict, PluginExecutionResult, PluginSpec


class SubprocessPluginRunner:
    def __init__(self, python_executable: str = sys.executable, project_root: Optional[Path] = None) -> None:
        self.python_executable = python_executable
        self.project_root = project_root or Path(__file__).resolve().parent.parent

    def run(self, plugin: PluginSpec, data: JSONDict, timeout_seconds: float) -> PluginExecutionResult:
        started_at = time.perf_counter()
        payload = json.dumps({"data": data}, ensure_ascii=False)
        command = [
            self.python_executable,
            "-m",
            "plugin_system.worker",
            "--plugin",
            str(plugin.path),
        ]

        try:
            completed = subprocess.run(
                command,
                input=payload,
                capture_output=True,
                text=True,
                encoding="utf-8",
                cwd=str(self.project_root),
                timeout=timeout_seconds,
            )
        except subprocess.TimeoutExpired:
            return self._failed(plugin, started_at, f"timeout after {timeout_seconds:.2f}s")

        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or "").strip()
            return self._failed(
                plugin,
                started_at,
                f"worker exited with code {completed.returncode}: {detail[:1000]}",
            )

        try:
            message = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            return self._failed(plugin, started_at, f"invalid worker response: {exc}")

        if not isinstance(message, dict):
            return self._failed(plugin, started_at, "worker response must be a JSON object")

        if message.get("ok") is True:
            result = message.get("result")
            if not isinstance(result, dict):
                return self._failed(plugin, started_at, "plugin result must be a JSON object")
            return PluginExecutionResult(
                name=plugin.name,
                version=plugin.version,
                status="success",
                ok=True,
                result=result,
                elapsed_ms=_elapsed_ms(started_at),
            )

        return self._failed(plugin, started_at, str(message.get("error") or "unknown plugin error"))

    def _failed(self, plugin: PluginSpec, started_at: float, error: str) -> PluginExecutionResult:
        return PluginExecutionResult(
            name=plugin.name,
            version=plugin.version,
            status="failed",
            ok=False,
            error=error,
            elapsed_ms=_elapsed_ms(started_at),
        )


def _elapsed_ms(started_at: float) -> float:
    return (time.perf_counter() - started_at) * 1000
