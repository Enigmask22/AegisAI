# Security Checklist

## 1. Identity & Access

- [ ] Bật RBAC theo role (sales, support, admin, ai-ops).
- [ ] Enforce access scope khi retrieval (`internal`, `confidential`).
- [ ] Cấu hình row-level security cho dữ liệu theo tenant.

## 2. Data Protection

- [ ] PII masking trước khi chunking/indexing.
- [ ] Encrypt secrets bằng vault hoặc secret manager.
- [ ] Không log raw dữ liệu nhạy cảm vào application logs.

## 3. Model Safety

- [ ] Guardrails cho prompt injection và policy violation.
- [ ] Strict mode trả lời "không đủ bằng chứng" khi thiếu citation.
- [ ] Ghi lại tool calls để audit.

## 4. Runtime Security

- [ ] Container base images được quét CVE định kỳ.
- [ ] Hạn chế egress network cho model-serving pods.
- [ ] Cấu hình resource limits/requests cho API và workers.

## 5. Governance & Compliance

- [ ] Có immutable audit logs cho truy vấn nhạy cảm.
- [ ] Có incident response runbook.
- [ ] Có model card + release notes cho mỗi lần phát hành model.
