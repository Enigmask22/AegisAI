import hashlib
import json
import logging
import time
from pathlib import Path

LOGGER = logging.getLogger(__name__)


def run_ingestion(output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = time.time()

    accounts = [
        {
            "account_id": "acc_001",
            "tenant_id": "tenant_alpha",
            "company_size": 1200,
            "engagement_score": 0.82,
            "deal_velocity_30d": 0.75,
            "renewal_risk_score": 0.21,
        },
        {
            "account_id": "acc_002",
            "tenant_id": "tenant_alpha",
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
            "tenant_id": "global",
            "source_version": "v1.0.0",
            "pii_masked": True,
        },
        {
            "source_id": "sop-support-015",
            "content": "Khi sự cố mức nghiêm trọng cao, phải tạo ticket escalation trong 15 phút.",
            "access_scope": "internal",
            "tenant_id": "global",
            "source_version": "v1.0.0",
            "pii_masked": True,
        },
    ]

    for doc in documents:
        doc["content_checksum"] = hashlib.sha256(
            doc["content"].encode("utf-8")
        ).hexdigest()[:16]
        doc["ingested_at"] = ts

    accounts_file = output_dir / "crm_accounts.json"
    docs_file = output_dir / "knowledge_docs.json"
    accounts_file.write_text(json.dumps(accounts, ensure_ascii=False, indent=2), encoding="utf-8")
    docs_file.write_text(json.dumps(documents, ensure_ascii=False, indent=2), encoding="utf-8")

    LOGGER.info("Ingestion complete: %s and %s", accounts_file, docs_file)
    return {"accounts": accounts_file, "documents": docs_file}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    run_ingestion(Path("artifacts/raw"))
