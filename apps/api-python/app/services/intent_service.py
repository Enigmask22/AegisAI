from app.core.metrics import record_intent_route_accuracy
from app.schemas.intent import IntentResponse


class IntentService:
    def __init__(self) -> None:
        self._intent_keywords: dict[str, tuple[str, ...]] = {
            "product_question": ("product", "feature", "pricing", "plan"),
            "contract_issue": ("contract", "clause", "term", "renewal"),
            "support_escalation": ("error", "bug", "incident", "escalate", "urgent"),
            "sales_follow_up": ("deal", "pipeline", "follow up", "opportunity", "lead"),
        }
        self._route_map: dict[str, str] = {
            "product_question": "enterprise_assistant",
            "contract_issue": "contract_vlm_agent",
            "support_escalation": "action_agent",
            "sales_follow_up": "gtm_insight_agent",
        }

    def classify(self, text: str, tenant_id: str | None = None) -> IntentResponse:
        normalized = text.strip().lower()
        best_intent = "product_question"
        best_score = 0.20

        for intent, keywords in self._intent_keywords.items():
            hits = sum(1 for keyword in keywords if keyword in normalized)
            if hits == 0:
                continue
            score = min(0.99, 0.45 + (hits / len(keywords)) * 0.55)
            if score > best_score:
                best_score = score
                best_intent = intent

        route_target = self._route_map[best_intent]
        _ = tenant_id
        record_intent_route_accuracy(is_success=best_score >= 0.50)
        return IntentResponse(intent=best_intent, score=round(best_score, 4), route_target=route_target)
