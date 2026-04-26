class CriticAgent:
    def evaluate(self, citation_count: int, tool_call_count: int, intent_score: float) -> float:
        confidence = 0.35
        confidence += min(0.30, citation_count * 0.10)
        confidence += min(0.15, tool_call_count * 0.05)
        confidence += min(0.20, intent_score * 0.20)
        return round(max(0.0, min(1.0, confidence)), 4)
