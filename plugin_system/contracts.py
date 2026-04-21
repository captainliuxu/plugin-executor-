from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional, Protocol, runtime_checkable


JSONDict = Dict[str, Any]


@runtime_checkable
class Plugin(Protocol):
    name: str
    version: str

    def run(self, data: JSONDict) -> JSONDict:
        ...


class PluginStatus(str, Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"
    ERROR = "error"


@dataclass(frozen=True)
class PluginSpec:
    module: str
    path: Path
    name: str
    version: str
    status: PluginStatus
    error: Optional[str] = None
    modified_at: float = 0.0

    def to_dict(self) -> JSONDict:
        return {
            "name": self.name,
            "version": self.version,
            "status": self.status.value,
            "module": self.module,
            "path": str(self.path),
            "modified_at": self.modified_at,
            "error": self.error,
        }


@dataclass(frozen=True)
class PluginExecutionResult:
    name: str
    version: str
    status: str
    ok: bool
    result: Optional[JSONDict] = None
    error: Optional[str] = None
    elapsed_ms: float = 0.0

    def to_dict(self) -> JSONDict:
        return {
            "name": self.name,
            "version": self.version,
            "status": self.status,
            "ok": self.ok,
            "result": self.result,
            "error": self.error,
            "elapsed_ms": round(self.elapsed_ms, 2),
        }
