from dataclasses import dataclass

from app.schemas.insights import InsightResponse


@dataclass(frozen=True)
class AccountSignal:
    tenant_id: str
    company_size: int
    engagement_score: float
    deal_velocity_30d: float
    renewal_risk_score: float


class InsightService:
    def __init__(self) -> None:
        self._account_signals: dict[str, AccountSignal] = {
            "acc_001": AccountSignal(
                tenant_id="tenant_alpha",
                company_size=1200,
                engagement_score=0.82,
                deal_velocity_30d=0.75,
                renewal_risk_score=0.21,
            ),
            "acc_002": AccountSignal(
                tenant_id="tenant_alpha",
                company_size=340,
                engagement_score=0.41,
                deal_velocity_30d=0.30,
                renewal_risk_score=0.77,
            ),
            "acc_003": AccountSignal(
                tenant_id="tenant_beta",
                company_size=80,
                engagement_score=0.56,
                deal_velocity_30d=0.48,
                renewal_risk_score=0.44,
            ),
        }

    def generate_account_insight(self, account_id: str, window_days: int, tenant_id: str) -> InsightResponse:
        signal = self._account_signals.get(account_id)
        if signal is not None and signal.tenant_id not in {"global", tenant_id}:
            raise PermissionError("Tenant hiện tại không có quyền truy cập account này.")

        if signal is None:
            signal = AccountSignal(
                tenant_id=tenant_id,
                company_size=100,
                engagement_score=0.50,
                deal_velocity_30d=0.50,
                renewal_risk_score=0.50,
            )

        risk_score = self._estimate_risk(signal)
        risk_level = self._to_risk_level(risk_score)

        opportunities = self._build_opportunities(signal)
        recommended_actions = self._build_actions(signal, risk_level)
        evidence_refs = [
            f"crm://account/{account_id}",
            f"crm://signals/window/{window_days}d",
            f"crm://tenant/{tenant_id}",
        ]

        summary = (
            f"Tài khoản {account_id} có engagement {signal.engagement_score:.2f}, "
            f"deal momentum {signal.deal_velocity_30d:.2f}, "
            f"renewal risk {signal.renewal_risk_score:.2f}."
        )

        return InsightResponse(
            summary=summary,
            risk_level=risk_level,
            opportunities=opportunities,
            recommended_actions=recommended_actions,
            evidence_refs=evidence_refs,
        )

    @staticmethod
    def _estimate_risk(signal: AccountSignal) -> float:
        risk = (1 - signal.engagement_score) * 0.35
        risk += (1 - signal.deal_velocity_30d) * 0.20
        risk += signal.renewal_risk_score * 0.45
        return max(0.0, min(1.0, risk))

    @staticmethod
    def _to_risk_level(risk_score: float) -> str:
        if risk_score >= 0.67:
            return "high"
        if risk_score >= 0.40:
            return "medium"
        return "low"

    @staticmethod
    def _build_opportunities(signal: AccountSignal) -> list[str]:
        opportunities: list[str] = []
        if signal.engagement_score >= 0.70:
            opportunities.append("Upsell sang gói advanced analytics")
        if signal.deal_velocity_30d >= 0.60:
            opportunities.append("Đẩy nhanh deal bằng bundled contract")
        if signal.company_size <= 500:
            opportunities.append("Đề xuất package onboarding tự động")
        if not opportunities:
            opportunities.append("Tập trung tăng usage trước khi mở rộng gói")
        return opportunities

    @staticmethod
    def _build_actions(signal: AccountSignal, risk_level: str) -> list[str]:
        actions = ["Gửi summary hiệu năng account cho CSM mỗi tuần"]
        if risk_level in {"high", "medium"}:
            actions.append("Lên lịch business review trong 7 ngày")
        if signal.renewal_risk_score > 0.65:
            actions.append("Kích hoạt playbook giữ chân trước kỳ gia hạn")
        if signal.engagement_score < 0.50:
            actions.append("Tạo ticket hướng dẫn user adoption")
        return actions
