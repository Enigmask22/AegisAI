import pytest
from app.services.insight_service import InsightService


def test_generate_insight_contains_references() -> None:
    service = InsightService()
    response = service.generate_account_insight("acc_001", 30, tenant_id="tenant_alpha")

    assert response.risk_level in {"low", "medium", "high"}
    assert len(response.evidence_refs) >= 2
    assert any(ref.startswith("crm://") for ref in response.evidence_refs)


def test_generate_insight_tenant_forbidden() -> None:
    service = InsightService()
    with pytest.raises(PermissionError):
        service.generate_account_insight("acc_003", 30, tenant_id="tenant_alpha")
