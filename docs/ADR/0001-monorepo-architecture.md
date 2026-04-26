# ADR-0001: Monorepo Architecture for Enterprise AI Copilot

## Status

Accepted

## Context

Project cần đồng bộ nhiều thành phần: API, AI runtime, pipelines, training, evaluation, infra và docs. Kiến trúc phân tán nhiều repo sẽ tăng overhead phối hợp và khó enforce release gates.

## Decision

Sử dụng monorepo với cấu trúc module hóa theo domain:

- apps/\* cho application interfaces.
- ai/\* cho runtime AI logic.
- pipelines/\* cho dữ liệu.
- training/_ và evaluation/_ cho model lifecycle.
- infra/\* cho deployment và observability.

## Consequences

Ưu điểm:

- Đồng bộ schema/contracts tốt hơn.
- CI pipeline dễ enforce chất lượng end-to-end.
- Thuận tiện cho portfolio enterprise simulation.

Nhược điểm:

- Build matrix phức tạp hơn khi mở rộng.
- Cần kỷ luật module boundaries để tránh coupling.
