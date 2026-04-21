from __future__ import annotations

from typing import Any, Dict


class WordCountPlugin:
    name = "word-count"
    version = "1.0.0"

    def run(self, data: Dict[str, Any]) -> Dict[str, Any]:
        text = str(data.get("text", ""))
        words = [word for word in text.split() if word]
        return {
            "words": len(words),
            "characters": len(text),
            "empty": not bool(text.strip()),
        }


plugin = WordCountPlugin()
