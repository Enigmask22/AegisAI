from app.services.intent_service import IntentService


def test_classify_contract_issue() -> None:
    service = IntentService()
    response = service.classify("Need contract clause review before renewal")
    assert response.intent == "contract_issue"
    assert response.route_target == "contract_vlm_agent"
    assert 0.0 <= response.score <= 1.0


def test_classify_support_escalation() -> None:
    service = IntentService()
    response = service.classify("Urgent incident and bug escalation")
    assert response.intent == "support_escalation"
    assert response.route_target == "action_agent"
