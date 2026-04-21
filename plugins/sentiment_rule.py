from __future__ import annotations

from typing import Any, Dict


class SentimentRulePlugin:
    name = "sentiment-rule"
    version = "1.0.0"

    positive_words = {"good", "great", "flexible", "reliable", "fast", "stable"}
    negative_words = {"bad", "slow", "broken", "error", "unstable"}

    def run(self, data: Dict[str, Any]) -> Dict[str, Any]:
        text = str(data.get("text", "")).lower()
        tokens = [token.strip(".,!?;:()[]{}\"'") for token in text.split()]
        positive = sum(1 for token in tokens if token in self.positive_words)
        negative = sum(1 for token in tokens if token in self.negative_words)

        if positive > negative:
            label = "positive"
        elif negative > positive:
            label = "negative"
        else:
            label = "neutral"

        return {
            "label": label,
            "positive_hits": positive,
            "negative_hits": negative,
        }


plugin = SentimentRulePlugin()
