# Release Notes v0.1.0

## Highlights

- Hoàn thiện monorepo AegisAI Enterprise Copilot theo blueprint LLM/VLM/Agentic RAG.
- Cung cấp 4 API MVP: insights, chat, intent, vlm.
- Có pipelines ingestion/feature/indexing và training/evaluation/compression baselines.
- Thêm Node gateway integration layer.
- Thiết lập CI quality gates (lint + tests + smoke pipelines).
- Bổ sung monitoring artifacts (Prometheus config, alert rules, dashboard template).
- Bổ sung security artifacts (checklist + threat model).

## Quality Status

- Python tests: pass.
- Ruff lint: pass.
- Gateway TypeScript build: pass.
- Offline evaluation + pipeline scripts: pass.

## Known Limitations

- Runtime hiện là baseline/mock cho local profile; chưa tích hợp model serving thật (vLLM/TensorRT-LLM).
- Metrics endpoints chưa được instrument đầy đủ Prometheus exporter ở API/gateway.

## Next Iteration

- Tích hợp auth RBAC thực tế và tenant isolation.
- Triển khai tracing OpenTelemetry toàn bộ agent/tool chain.
- Nâng cấp production deployment manifests + autoscaling policies.
