from __future__ import annotations

from typing import Any, Dict, List


class NumberStatsPlugin:
    name = "number-stats"
    version = "1.0.0"

    def run(self, data: Dict[str, Any]) -> Dict[str, Any]:
        raw_numbers = data.get("numbers", [])
        if not isinstance(raw_numbers, list):
            return {"count": 0, "sum": 0, "average": None, "ignored": ["numbers is not a list"]}

        numbers: List[float] = []
        ignored: List[Any] = []
        for item in raw_numbers:
            try:
                numbers.append(float(item))
            except (TypeError, ValueError):
                ignored.append(item)

        if not numbers:
            return {"count": 0, "sum": 0, "average": None, "ignored": ignored}

        total = sum(numbers)
        return {
            "count": len(numbers),
            "sum": total,
            "min": min(numbers),
            "max": max(numbers),
            "average": total / len(numbers),
            "ignored": ignored,
        }


plugin = NumberStatsPlugin()
