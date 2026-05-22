import json
import logging
from dataclasses import dataclass
from pathlib import Path

from app.schemas.insights import InsightResponse

logger = logging.getLogger(__name__)

INSIGHTS_SYSTEM_PROMPT = (
    "Bạn là chuyên viên phân tích kinh doanh của AegisAI. "
    "Dựa trên số liệu account được cung cấp, hãy đưa ra phân tích ngắn gọn, "
    "cơ hội và hành động đề xuất. Trả lời bằng tiếng Việt."
)

INSIGHTS_PROMPT = """Phân tích tài khoản {account_id}:

- Quy mô công ty: {company_size} nhân viên
- Điểm engagement: {engagement_score:.0%}
- Tốc độ deal (30 ngày): {deal_velocity:.0%}
- Nguy cơ không gia hạn: {renewal_risk:.0%}
- Cửa sổ phân tích: {window_days} ngày

Dựa trên số liệu trên:
1. Tóm tắt tình trạng tài khoản (1-2 câu)
2. Liệt kê 2-3 cơ hội kinh doanh
3. Đề xuất 2-3 hành động cụ thể cho CSM

Trả lời dưới dạng JSON:
{{
  "summary": "...",
  "opportunities": ["...", "..."],
  "recommended_actions": ["...", "..."]
}}"""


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
                tenant_id="tenant_alpha", company_size=1200,
                engagement_score=0.82, deal_velocity_30d=0.75, renewal_risk_score=0.21,
            ),
            "acc_002": AccountSignal(
                tenant_id="tenant_alpha", company_size=340,
                engagement_score=0.41, deal_velocity_30d=0.30, renewal_risk_score=0.77,
            ),
            "acc_003": AccountSignal(
                tenant_id="tenant_beta", company_size=80,
                engagement_score=0.56, deal_velocity_30d=0.48, renewal_risk_score=0.44,
            ),
        }
        # Merge pipeline artifacts if available
        self._load_pipeline_signals()

    def _load_pipeline_signals(self) -> None:
        artifacts_path = Path("artifacts/features/account_signals.json")
        if not artifacts_path.exists():
            return
        try:
            rows = json.loads(artifacts_path.read_text(encoding="utf-8"))
            for row in rows:
                acc_id = row.get("account_id", "")
                if acc_id and acc_id not in self._account_signals:
                    self._account_signals[acc_id] = AccountSignal(
                        tenant_id=row.get("tenant_id", "global"),
                        company_size=row.get("company_size", 100),
                        engagement_score=row.get("engagement_score", 0.5),
                        deal_velocity_30d=row.get("deal_velocity_30d", 0.5),
                        renewal_risk_score=row.get("renewal_risk_score", 0.5),
                    )
            logger.info("Loaded %d account signals from pipeline artifacts.", len(rows))
        except Exception as exc:
            logger.warning("Failed to load pipeline signals: %s", exc)

    def generate_account_insight(self, account_id: str, window_days: int, tenant_id: str) -> InsightResponse:
        signal = self._account_signals.get(account_id)
        if signal is not None and signal.tenant_id not in {"global", tenant_id}:
            raise PermissionError("Tenant hiện tại không có quyền truy cập account này.")

        if signal is None:
            signal = AccountSignal(
                tenant_id=tenant_id, company_size=100,
                engagement_score=0.50, deal_velocity_30d=0.50, renewal_risk_score=0.50,
            )

        risk_score = self._estimate_risk(signal)
        risk_level = self._to_risk_level(risk_score)

        # Try LLM-powered insights; fall back to rule-based
        try:
            summary, opportunities, actions = self._llm_insights(signal, account_id, window_days)
        except Exception as exc:
            logger.warning("LLM insights failed (%s), using rule-based fallback.", exc)
            summary = (
                f"Tài khoản {account_id} có engagement {signal.engagement_score:.2f}, "
                f"deal momentum {signal.deal_velocity_30d:.2f}, "
                f"renewal risk {signal.renewal_risk_score:.2f}."
            )
            opportunities = self._build_opportunities(signal)
            actions = self._build_actions(signal, risk_level)

        evidence_refs = [
            f"crm://account/{account_id}",
            f"crm://signals/window/{window_days}d",
            f"crm://tenant/{tenant_id}",
        ]

        return InsightResponse(
            summary=summary,
            risk_level=risk_level,
            opportunities=opportunities,
            recommended_actions=actions,
            evidence_refs=evidence_refs,
        )

    def _llm_insights(self, signal: AccountSignal, account_id: str, window_days: int) -> tuple[str, list[str], list[str]]:
        from app.services.llm_service import get_llm_service

        prompt = INSIGHTS_PROMPT.format(
            account_id=account_id,
            company_size=signal.company_size,
            engagement_score=signal.engagement_score,
            deal_velocity=signal.deal_velocity_30d,
            renewal_risk=signal.renewal_risk_score,
            window_days=window_days,
        )

        llm = get_llm_service()
        raw = llm.generate(
            prompt=prompt,
            max_new_tokens=256,
            temperature=0.2,
            system_prompt=INSIGHTS_SYSTEM_PROMPT,
        )

        # Parse JSON from LLM response (handle markdown code fences)
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]
            if raw.endswith("```"):
                raw = raw[:-3]
        data = json.loads(raw)
        return (
            str(data.get("summary", "")),
            [str(o) for o in data.get("opportunities", [])],
            [str(a) for a in data.get("recommended_actions", [])],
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
