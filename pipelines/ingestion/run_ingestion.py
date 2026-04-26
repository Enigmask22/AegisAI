import json
import logging
from pathlib import Path

LOGGER = logging.getLogger(__name__)


def run_ingestion(output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    accounts = [
        {
            "account_id": "acc_001",
            "company_size": 1200,
            "engagement_score": 0.82,
            "deal_velocity_30d": 0.75,
            "renewal_risk_score": 0.21,
        },
        {
            "account_id": "acc_002",
            "company_size": 340,
            "engagement_score": 0.41,
            "deal_velocity_30d": 0.30,
            "renewal_risk_score": 0.77,
        },
    ]

    documents = [
        {
            "source_id": "policy-security-001",
            "content": "Mọi truy vấn dữ liệu nhạy cảm phải có kiểm tra RBAC và audit log đầy đủ.",
            "access_scope": "internal",
        },
        {
            "source_id": "sop-support-015",
            "content": "Khi sự cố mức nghiêm trọng cao, phải tạo ticket escalation trong 15 phút.",
            "access_scope": "internal",
        },
    ]

    accounts_file = output_dir / "crm_accounts.json"
    docs_file = output_dir / "knowledge_docs.json"
    accounts_file.write_text(json.dumps(accounts, ensure_ascii=False, indent=2), encoding="utf-8")
    docs_file.write_text(json.dumps(documents, ensure_ascii=False, indent=2), encoding="utf-8")

    LOGGER.info("Hoàn tất ingestion: %s và %s", accounts_file, docs_file)
    return {"accounts": accounts_file, "documents": docs_file}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    run_ingestion(Path("artifacts/raw"))
