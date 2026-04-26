# Threat Model

## 1. Assets cần bảo vệ

- Dữ liệu CRM (account, pipeline, renewal signals).
- Tài liệu nội bộ và hợp đồng (policy/SOP/contracts).
- API keys, service credentials, model artifacts.

## 2. Entry points

- Chat API (`/api/v1/chat/query`).
- VLM analyze API (`/api/v1/vlm/analyze`).
- Gateway integration endpoints.
- Pipeline ingestion từ nguồn ngoài.

## 3. Threat scenarios

1. Prompt injection để lộ dữ liệu confidential.
2. Tool misuse tạo ticket hoặc gọi CRM ngoài policy.
3. Data poisoning trong ingestion/training dataset.
4. Unauthorized access do thiếu role checks.
5. Model output hallucination gây quyết định sai.

## 4. Mitigations

- Enforce role-based retrieval filtering.
- Guardrails + critic check trước khi trả lời.
- Dataset validation + schema contracts trước train/index.
- Audit toàn bộ tool calls.
- Canary rollout + offline/online eval gate trước production.

## 5. Residual risks

- Hallucination không thể triệt tiêu 100% với model nhỏ 3B/4B.
- VLM OCR sai lệch với tài liệu scan chất lượng thấp.
- Cần bổ sung WAF/rate-limit khi triển khai Internet-facing.
