from __future__ import annotations

from typing import Any, Dict


class FailingDemoPlugin:
    name = "failing-demo"
    version = "1.0.0"

    def run(self, data: Dict[str, Any]) -> Dict[str, Any]:
        raise RuntimeError("This demo plugin fails intentionally.")


plugin = FailingDemoPlugin()
