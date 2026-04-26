import json
import logging
from pathlib import Path

LOGGER = logging.getLogger(__name__)


def _calc_health_score(engagement: float, velocity: float, renewal_risk: float) -> float:
    score = engagement * 0.45 + velocity * 0.35 + (1 - renewal_risk) * 0.20
    return round(max(0.0, min(1.0, score)), 4)


def build_account_signals(input_file: Path, output_file: Path) -> Path:
    rows = json.loads(input_file.read_text(encoding="utf-8"))
    signals = []

    for row in rows:
        health_score = _calc_health_score(
            engagement=row["engagement_score"],
            velocity=row["deal_velocity_30d"],
            renewal_risk=row["renewal_risk_score"],
        )
        signals.append(
            {
                "account_id": row["account_id"],
                "company_size": row["company_size"],
                "engagement_score": row["engagement_score"],
                "deal_velocity_30d": row["deal_velocity_30d"],
                "renewal_risk_score": row["renewal_risk_score"],
                "account_health_score": health_score,
            }
        )

    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(signals, ensure_ascii=False, indent=2), encoding="utf-8")
    LOGGER.info("Feature signals được ghi tại: %s", output_file)
    return output_file


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    build_account_signals(
        input_file=Path("artifacts/raw/crm_accounts.json"),
        output_file=Path("artifacts/features/account_signals.json"),
    )
