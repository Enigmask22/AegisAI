# System Overview

## Mục tiêu

AegisAI Enterprise Copilot là nền tảng AI đa tác vụ gồm GTM insights, enterprise chatbot, document intelligence và intent routing cho môi trường doanh nghiệp.

## Thành phần chính

1. Data layer: CRM, knowledge docs, support tickets.
2. AI runtime: orchestrator, RAG, intent classifier, VLM analyzer.
3. Application layer: FastAPI endpoints và Node.js gateway.
4. Ops layer: CI/CD, Docker/K8s, monitoring, evaluation pipeline.

## Luồng xử lý

1. Ingestion lấy dữ liệu CRM + docs.
2. Feature/index pipeline tạo account signals và knowledge chunks.
3. API nhận request, classify intent, route tool chain, retrieve context và trả kết quả có citation.
4. Evaluation và monitoring theo dõi chất lượng/latency để release gate model.
