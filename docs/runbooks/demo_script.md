# MVP Demo Script

## 1. Chuẩn bị môi trường

1. Kích hoạt `.venv`.
2. Chạy API Python.
3. (Tuỳ chọn) chạy gateway Node.

## 2. Kịch bản demo

### Scenario A: Account Insight Generation

- Call `POST /api/v1/insights/accounts/acc_001`
- Nhấn mạnh: risk level + recommended actions + evidence refs.

### Scenario B: Enterprise Chatbot with Citations

- Call `POST /api/v1/chat/query` với `tool_mode=strict`.
- Nhấn mạnh: citations, tools_used, confidence.

### Scenario C: Contract/Image QA (VLM)

- Call `POST /api/v1/vlm/analyze` với `contract_scan.pdf`.
- Nhấn mạnh: extracted_text, answer, bbox_refs.

### Scenario D: Intent Routing

- Call `POST /api/v1/intent/classify` với câu support escalation.
- Nhấn mạnh: intent + route_target mapping.

### Scenario E: Monitoring Snapshot

- Mở Prometheus/Grafana dashboard.
- Nhấn mạnh: latency, error rate, grounded-rate alerts.

## 3. Talking points cho phỏng vấn

- Kiến trúc 4060 8GB-first nhưng scale được lên vLLM distributed.
- Có đầy đủ lifecycle: ingestion -> train -> compress -> evaluate -> deploy -> monitor.
- Có guardrails, threat model, release gates và runbook vận hành.
