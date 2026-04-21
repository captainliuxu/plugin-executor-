from __future__ import annotations

import time
from typing import Any, Dict


class SlowDemoPlugin:
    name = "slow-demo"
    version = "1.0.0"

    def run(self, data: Dict[str, Any]) -> Dict[str, Any]:
        time.sleep(10)
        return {"finished": True}


plugin = SlowDemoPlugin()
