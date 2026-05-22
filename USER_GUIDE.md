# AegisAI Enterprise Copilot — Hướng Dẫn Sử Dụng Toàn Diện

**Version:** 0.1.0 | **Cập nhật:** 2026-05-23

---

## Mục Lục

1. [Tổng quan hệ thống](#1-tổng-quan-hệ-thống)
2. [Cài đặt môi trường](#2-cài-đặt-môi-trường)
3. [Khởi chạy hệ thống](#3-khởi-chạy-hệ-thống)
4. [Hướng dẫn sử dụng Web Console](#4-hướng-dẫn-sử-dụng-web-console)
5. [API Endpoints](#5-api-endpoints)
6. [Enterprise Pipeline](#6-enterprise-pipeline)
7. [AI Modules](#7-ai-modules)
8. [Pipelines (Data & Index)](#8-pipelines-data--index)
9. [Training (Huấn luyện)](#9-training-huấn-luyện)
10. [Evaluation (Đánh giá)](#10-evaluation-đánh-giá)
11. [Testing (Kiểm thử)](#11-testing-kiểm-thử)
12. [Monitoring & Observability](#12-monitoring--observability)
13. [Docker & Kubernetes](#13-docker--kubernetes)
14. [Cấu hình tham chiếu](#14-cấu-hình-tham-chiếu)
15. [Bảo mật & Best Practices](#15-bảo-mật--best-practices)
16. [Khắc phục sự cố](#16-khắc-phục-sự-cố)

---

## 1. Tổng Quan Hệ Thống

AegisAI Enterprise Copilot là nền tảng AI doanh nghiệp với kiến trúc **data → model → product → MLOps → scale**:

```
┌─────────────────────────────────────────────────────────────────┐
│                   Web Console (React :5173)                      │
│          Dashboard | Chat | Intent | VLM | Insights | Docs       │
└──────────────────────────┬──────────────────────────────────────┘
                           │ proxy /api → :8080
┌──────────────────────────▼──────────────────────────────────────┐
│                   Gateway (Node.js :8080)                        │
│            Auth header check, routing, metrics, streaming        │
└──────────────────────────┬──────────────────────────────────────┘
                           │ forward → :8000
┌──────────────────────────▼──────────────────────────────────────┐
│               API Python (FastAPI :8000)                         │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────────┐   │
│  │  Chat    │ Insights │  Intent  │   VLM    │  Documents   │   │
│  │  Route   │  Route   │  Route   │  Route   │  Route        │   │
│  └────┬─────┴────┬─────┴────┬─────┴────┬─────┴──────┬───────┘   │
│       │          │          │          │            │           │
│  ┌────▼──────────▼──────────▼──────────▼────────────▼───────┐   │
│  │                 AI Runtime (orchestrator)                 │   │
│  │     Planner → RouteEngine → ToolRegistry → Critic         │   │
│  └────┬──────────────┬──────────────┬───────────────────────┘   │
│       │              │              │                           │
│  ┌────▼───┐  ┌──────▼──────┐  ┌────▼────────┐                  │
│  │  RAG   │  │ Intent Cls  │  │ VLM Analyzer│                  │
│  │(Chroma)│  │ (Keyword)   │  │ (LLM-power) │                  │
│  │+Rerank │  │             │  │             │                  │
│  └────────┘  └─────────────┘  └─────────────┘                  │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │       LLM Service (Qwen2.5-3B + 4-bit NF4, GPU)         │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

**Thành phần chính:**

| Module | Vai trò |
|--------|---------|
| `ai/rag` | RAG: chunking (800-char sentence-aware), embedding (384-dim), ChromaDB, cross-encoder reranker |
| `ai/llm` | LLM inference với 4-bit NF4 quantization, streaming token-by-token |
| `ai/orchestrator` | Planner → RouteEngine → ToolRegistry (real services) → Critic |
| `ai/intent` | Phân loại ý định 4 lớp (keyword-based) |
| `ai/vlm` | Phân tích tài liệu: extract text thật + LLM-powered Q&A |
| `pipelines/` | Data ingestion, feature store, indexing |
| `evaluation/` | Offline eval (8 samples), release gate, online metrics, red-team |
| `training/` | QLoRA SFT, distillation, intent classifier, VLM LoRA, quant benchmark |
| `apps/api-python` | FastAPI REST API (6 route modules) |
| `apps/gateway-node` | Express gateway (auth, routing, metrics, streaming proxy) |
| `apps/web-console` | React + shadcn/ui (6 tabs, streaming, file upload) |

---

## 2. Cài Đặt Môi Trường

### Yêu cầu hệ thống

- **OS:** Windows 10/11, Linux (Ubuntu 22.04+), macOS 13+
- **Python:** 3.11 hoặc 3.12
- **Node.js:** 18+ (cho Gateway và Web Console)
- **GPU (khuyến nghị):** 8GB+ VRAM (RTX 3060/4060) cho LLM inference
- **Ổ cứng:** ~10GB cho models + dependencies + ChromaDB

### Cài đặt

```bash
# 1. Clone repository
git clone <repo-url>
cd AegisAI_Enterprise_Copilot

# 2. Tạo virtual environment
python -m venv .venv

# 3. Kích hoạt virtual environment
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

# 4. Cài đặt dependencies
pip install -e ".[full]"          # Tất cả: LLM + RAG + Training + Dev

# 5. Cấu hình môi trường
cp .env.example .env

# 6. Cài Node dependencies
cd apps/gateway-node && npm install && cd ../..
cd apps/web-console && npm install && cd ../..
```

### Xác nhận cài đặt

```bash
# Kiểm tra GPU (phải hiện True + tên GPU)
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}'); print(f'GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"NONE\"}')"

# Kiểm tra RAG module
python -c "from ai.rag.retriever.embedding_retriever import EmbeddingRetriever; print('RAG OK')"

# Kiểm tra API
python -c "from app.main import app; print(f'API OK: {app.title}')"
```

> **Quan trọng:** Nếu CUDA = False, PyTorch đang là bản CPU-only. Cài lại:
> ```bash
> pip uninstall torch torchvision torchaudio -y
> pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
> ```

---

## 3. Khởi Chạy Hệ Thống

### 3.1 Chạy đầy đủ (3 terminal)

```bash
# Terminal 1: Python API
cd apps/api-python
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Gateway
cd apps/gateway-node
npm run dev

# Terminal 3: Web Console
cd apps/web-console
npm run dev
```

Mở **http://127.0.0.1:5173** để sử dụng toàn bộ tính năng.

**Startup log mong đợi (Terminal 1):**
```
[AegisAI] GPU: NVIDIA GeForce RTX 4060 Laptop GPU (8.0 GB VRAM)
[AegisAI] Starting in dev mode (auth=on)
✅ Embedding model loaded on cuda. Dim=384
✅ LLMService đã sẵn sàng.
```

### 3.2 Truy cập trực tiếp

| URL | Mô tả |
|-----|-------|
| http://127.0.0.1:5173 | Web Console (React UI) |
| http://127.0.0.1:8000/docs | Swagger UI (Python API) |
| http://127.0.0.1:8000/api/v1/health | Health check |
| http://127.0.0.1:8000/api/v1/ready | Readiness check |
| http://127.0.0.1:8000/api/v1/metrics | Prometheus metrics |

---

## 4. Hướng Dẫn Sử Dụng Web Console

### 4.1 Cấu hình Auth (Settings)

Trước khi dùng, cấu hình quyền truy cập qua nút **Settings** ở góc dưới sidebar:

| Trường | Giá trị | Mô tả |
|--------|---------|-------|
| Role | `admin` / `sales` / `support` / `legal` / `ops` | Quyền truy cập endpoint |
| Tenant ID | `tenant_alpha` / `tenant_beta` / `global` | Tổ chức |
| User ID | tuỳ ý (vd: `user_001`) | Định danh người dùng |

### 4.2 Tab Dashboard — Giám sát hệ thống

Hiển thị trạng thái toàn hệ thống:
- **Health card** — API còn sống không
- **Readiness card** — Dependency checks (vector store, LLM, config)
- **Gateway card** — Gateway metrics available
- **Dependency Checks** — Trạng thái từng dependency
- **Prometheus Metrics** — Metrics thô (request count, latency, RAG grounded rate)

### 4.3 Tab Chat — Trò chuyện RAG với Streaming

Tính năng chính — hỏi đáp dựa trên knowledge base nội bộ:

**Cách dùng:**
1. Chọn **scope**: `internal` (nội bộ) hoặc `confidential` (bảo mật)
2. Chọn **tool mode**:
   - `auto` — tự chọn tool phù hợp (mặc định)
   - `strict` — bắt buộc tool chain cho intent
   - `off` — không dùng tool, chỉ RAG retrieval
3. Nhập câu hỏi → Enter hoặc nút Gửi
4. Token hiển thị **từng từ một** (streaming) — không phải chờ hết
5. Citations hiện ngay khi RAG retrieval xong (~30ms)

**Panel bên phải:**
- **Orchestration Panel** — Plan steps (Intent → Retrieve → Tools → Critic) + Tools activated
- **Citations Panel** — Danh sách tài liệu nguồn kèm source_id và % relevance score

**Ví dụ câu hỏi:**
- `"Khi sự cố nghiêm trọng thì xử lý thế nào?"` → citation từ `sop-support-015`
- `"Quy trình onboarding khách hàng mới?"` → citation từ `onboarding-guide-v2`
- `"Làm sao để hủy điều khoản gia hạn tự động?"` → citation từ `contract-template-2026`

### 4.4 Tab Intent — Phân loại ý định

Kiểm tra hệ thống phân loại câu hỏi:

| Nhập | Kết quả mong đợi |
|------|-----------------|
| `"Need pricing and feature comparison"` | `product_question` → `enterprise_assistant` |
| `"Contract clause about renewal period"` | `contract_issue` → `contract_vlm_agent` |
| `"Urgent incident on production dashboard"` | `support_escalation` → `action_agent` |
| `"Follow up next deal stage"` | `sales_follow_up` → `gtm_insight_agent` |

**4 intent + route target:**

| Intent | Màu | Route đến |
|--------|------|-----------|
| `product_question` | Xanh dương | `enterprise_assistant` |
| `contract_issue` | Vàng | `contract_vlm_agent` |
| `support_escalation` | Đỏ | `action_agent` |
| `sales_follow_up` | Xanh lá | `gtm_insight_agent` |

### 4.5 Tab VLM — Phân tích tài liệu với LLM

Upload tài liệu (PDF, TXT, MD, JSON, CSV, ảnh) và đặt câu hỏi về nội dung:

**Cách dùng:**
1. Click vùng upload (hoặc kéo thả) để chọn file
2. Nhập câu hỏi về tài liệu
3. Nhấn **Analyze Document**
4. Hệ thống sẽ:
   - Extract text từ file (PDF → PyPDF2, text → UTF-8)
   - Gửi nội dung + câu hỏi đến LLM Qwen2.5-3B
   - Trả về câu trả lời dựa trên nội dung tài liệu

**Ví dụ:** Upload hợp đồng PDF → hỏi `"Điều khoản thanh toán thế nào?"` → LLM trả lời dựa trên nội dung thật của PDF.

### 4.6 Tab Insights — Phân tích sức khoẻ tài khoản

Phân tích chỉ số và đề xuất cho từng tài khoản khách hàng:

**Cách dùng:**
1. Chọn **Account ID**: `acc_001` (Alpha, low risk), `acc_002` (Alpha, high risk), `acc_003` (Beta)
2. Nhập **Window** (số ngày phân tích)
3. Nhấn **Generate Insights**
4. Kết quả:
   - **Risk Level** — LOW (xanh) / MEDIUM (vàng) / HIGH (đỏ)
   - **Summary** — LLM-generated phân tích tình trạng
   - **Opportunities** — Cơ hội upsell/mở rộng (LLM sinh)
   - **Recommended Actions** — Hành động đề xuất cho CSM (LLM sinh)
   - **Evidence References** — Link tham chiếu CRM

> **Lưu ý:** `acc_003` thuộc `tenant_beta` — đổi tenant trong Settings để truy cập.

### 4.7 Tab Documents — Quản lý Knowledge Base

CRUD tài liệu trong RAG knowledge base:

**Thêm tài liệu:**
1. Điền **Source ID** + **Content** + **Scope** + **Version**
2. Chọn **PII Masked** nếu cần
3. Nhấn **Add to Knowledge Base**

**Import file:**
1. Nhấn **Import File** → chọn file (PDF, TXT, MD, JSON, CSV)
2. Hệ thống tự động:
   - Extract text (PDF qua PyPDF2)
   - Chunk thành các đoạn 800 ký tự (sentence-aware, overlap 100)
   - Embed + lưu vào ChromaDB với governance metadata

**Xoá:** Nhấn icon thùng rác — tự động xoá tất cả chunks của document đó.

> **Quan trọng:** Document > 1000 ký tự sẽ được auto-chunk. Mỗi chunk có source_id dạng `filename_chunk_0`, `filename_chunk_1`. Khi xoá, tất cả chunks được xoá cùng lúc.

### 4.8 Mẹo sử dụng

| Vấn đề | Cách xử lý |
|--------|-----------|
| **401 Unauthorized** | Settings → đảm bảo Role và Tenant ID không trống |
| **403 Forbidden** | Role không có quyền endpoint đó. Đổi sang `admin` |
| **502 Bad Gateway** | Python API chưa chạy. Kiểm tra Terminal 1 |
| **Network Error** | Gateway chưa chạy. Kiểm tra Terminal 2 |
| **Citations trả về rỗng** | ChromaDB trống. Import documents vào tab Documents |
| **LLM generate lâu** | Đang chạy trên CPU? Kiểm tra log có `GPU: ...` không |
| **Muốn test API trực tiếp** | http://127.0.0.1:8000/docs (Swagger) |

---

## 5. API Endpoints

Tất cả endpoint prefix `/api/v1`. Auth qua headers:

```
X-User-Role: admin|sales|support|legal|ops
X-Tenant-Id: tenant_alpha|tenant_beta|global
X-User-Id: user_001 (tuỳ chọn)
```

### 5.1 Health & Metrics

| Method | Path | Auth | Mô tả |
|--------|------|------|-------|
| GET | `/health` | No | Liveness check |
| GET | `/ready` | No | Readiness + dependency checks |
| GET | `/metrics` | No | Prometheus metrics |

### 5.2 Chat (RAG + Streaming)

```bash
# Non-streaming
POST /api/v1/chat/query
# Auth: chat:query

curl -X POST http://127.0.0.1:8080/api/v1/chat/query \
  -H "Content-Type: application/json" \
  -H "X-User-Role: admin" \
  -H "X-Tenant-Id: tenant_alpha" \
  -d '{
    "user_id": "user_001",
    "query": "Khi sự cố nghiêm trọng thì xử lý thế nào?",
    "context_scope": "internal",
    "tool_mode": "auto"
  }'

# Streaming (SSE)
POST /api/v1/chat/query/stream
# Response: text/event-stream
# Events: citations → token token token ... → done
```

**Response (non-streaming):**
```json
{
  "answer": "Khi sự cố P1 xảy ra, cần tạo ticket escalation trong 15 phút...",
  "citations": [
    {"source_id": "sop-support-015", "quote": "Khi sự cố mức nghiêm trọng cao...", "score": 0.85}
  ],
  "tools_used": ["kb_search", "policy_check"],
  "plan_steps": [
    "Xác định intent cho câu hỏi: support_escalation",
    "Truy xuất tài liệu phù hợp theo quyền truy cập",
    "Kích hoạt tool chain cho intent: support_escalation",
    "Đánh giá grounding trước khi phản hồi"
  ],
  "confidence": 0.65
}
```

### 5.3 Intent Classification

```bash
POST /api/v1/intent/classify
# Auth: intent:classify

curl -X POST http://127.0.0.1:8080/api/v1/intent/classify \
  -H "Content-Type: application/json" \
  -H "X-User-Role: support" \
  -H "X-Tenant-Id: tenant_alpha" \
  -d '{"text": "contract clause and renewal timeline"}'
```

**Response:**
```json
{
  "intent": "contract_issue",
  "score": 0.75,
  "route_target": "contract_vlm_agent"
}
```

### 5.4 Account Insights

```bash
POST /api/v1/insights/accounts/{account_id}
# Auth: insights:read

curl -X POST http://127.0.0.1:8080/api/v1/insights/accounts/acc_001 \
  -H "Content-Type: application/json" \
  -H "X-User-Role: sales" \
  -H "X-Tenant-Id: tenant_alpha" \
  -d '{"window_days": 30}'
```

**Response (LLM-generated insights):**
```json
{
  "summary": "Tài khoản acc_001 có mức độ tương tác cao (82%)...",
  "risk_level": "low",
  "opportunities": ["Mở rộng gói Advanced Analytics", "Cross-sell module báo cáo"],
  "recommended_actions": ["Gửi báo cáo hiệu năng hàng tuần", "Lên lịch QBR quý tới"],
  "evidence_refs": ["crm://account/acc_001", "crm://signals/window/30d", "crm://tenant/tenant_alpha"]
}
```

### 5.5 VLM Document Analysis

```bash
POST /api/v1/vlm/analyze
# Auth: vlm:analyze
# Content-Type: multipart/form-data

curl -X POST http://127.0.0.1:8000/api/v1/vlm/analyze \
  -H "X-User-Role: legal" \
  -H "X-Tenant-Id: tenant_alpha" \
  -F "file=@contract.pdf" \
  -F "question=Điều khoản thanh toán thế nào?"
```

**Response:**
```json
{
  "extracted_text": "HỢP ĐỒNG DỊCH VỤ... (1000 ký tự preview)",
  "answer": "Theo Điều 4 của hợp đồng, thanh toán được thực hiện...",
  "bbox_refs": ["doc:15234chars"],
  "confidence": 0.78
}
```

### 5.6 Documents CRUD

| Method | Path | Auth | Mô tả |
|--------|------|------|-------|
| GET | `/documents` | chat:query | List tất cả documents (đã gộp chunks) |
| POST | `/documents` | chat:query | Thêm document (auto-chunk nếu > 1000 chars) |
| POST | `/documents/upload` | chat:query | Upload file (multipart, max 5MB) |
| DELETE | `/documents/{source_id}` | chat:query | Xoá document + tất cả chunks |

### 5.7 Phân quyền API

| Role | Chat | Insights | Intent | VLM | Documents |
|------|------|----------|--------|-----|-----------|
| admin | ✓ | ✓ | ✓ | ✓ | ✓ |
| sales | ✓ | ✓ | ✓ | ✗ | ✓ |
| support | ✓ | ✗ | ✓ | ✓ | ✓ |
| legal | ✓ | ✗ | ✓ | ✓ | ✓ |
| ops | ✓ | ✗ | ✓ | ✗ | ✓ |

---

## 6. Enterprise Pipeline

### 6.1 Workflow data → model → product → MLOps → scale

```
┌──────────────────────────────────────────────────────────────┐
│ 1. DATA              2. MODEL           3. EVAL              │
│ ┌──────────┐        ┌──────────┐       ┌──────────┐         │
│ │Ingestion │        │ Intent   │       │ Offline  │         │
│ │Feature   │ ──────►│ Training │──────►│ Eval     │───┐     │
│ │Indexing  │        │ Quant    │       │ Release  │   │     │
│ └──────────┘        │ Benchmark│       │ Gate     │   │     │
│                     └──────────┘       └──────────┘   │     │
│                                                        │     │
│ ┌──────────────────────────────────────────────────────▼──┐  │
│ │ 4. PRODUCT (SERVE)         5. SCALE                      │  │
│ │ ┌──────────┐              ┌──────────────┐               │  │
│ │ │ FastAPI  │              │ DockerCompose│               │  │
│ │ │ Gateway  │ ───────────► │ Kubernetes   │               │  │
│ │ │ Web UI   │              │ Terraform    │               │  │
│ │ └──────────┘              │ Prometheus   │               │  │
│ └───────────────────────────┴──────────────┘               │  │
│                                                            │  │
│ ┌── CI/CD (.github/workflows/ci.yml) ──────────────────┐   │  │
│ │ Lint → Tests → Stage 1→2→3→4→5 → Build Frontend      │   │  │
│ └──────────────────────────────────────────────────────┘   │  │
└──────────────────────────────────────────────────────────────┘
```

### 6.2 Chạy pipeline

```bash
# Chạy toàn bộ 5 stage
python pipelines/orchestration/run_enterprise_pipeline.py

# Chạy từng stage riêng
python pipelines/orchestration/run_enterprise_pipeline.py --stage data    # 1. DATA
python pipelines/orchestration/run_enterprise_pipeline.py --stage model   # 2. MODEL
python pipelines/orchestration/run_enterprise_pipeline.py --stage eval    # 3. EVAL
python pipelines/orchestration/run_enterprise_pipeline.py --stage serve   # 4. SERVE
python pipelines/orchestration/run_enterprise_pipeline.py --stage scale   # 5. SCALE

# Dry-run (kiểm tra không ghi file)
python pipelines/orchestration/run_enterprise_pipeline.py --dry-run

# Nightly job (ingestion + feature store + indexing)
python -m pipelines.scheduled_jobs.nightly
```

### 6.3 Kết quả mong đợi

| Stage | Steps | Output |
|-------|-------|--------|
| **1. DATA** | Ingestion → Feature Store → Indexing | `artifacts/raw/`, `artifacts/features/`, `artifacts/index/` |
| **2. MODEL** | Intent Training → Quant Benchmark | `artifacts/models/`, `artifacts/benchmarks/` |
| **3. EVAL** | Offline Eval → Release Gate | Intent acc ≥ 85%, Context recall ≥ 80%, Gate PASSED |
| **4. SERVE** | API Import → Routes Validate | 6 routes: health, chat, insights, intent, vlm, documents |
| **5. SCALE** | Docker → K8s → Terraform | `infra/docker/`, `infra/k8s/`, `infra/terraform/` |

---

## 7. AI Modules

### 7.1 RAG (Retrieval-Augmented Generation)

**Cấu trúc:**
```
ai/rag/
├── chunking/chunker.py         # Sentence-aware chunking (800 chars, 100 overlap)
├── prompting/templates.py      # Prompt builder với context boundary + anti-hallucination
├── reranker/reranker.py        # Cross-encoder reranker (cached) + lexical fallback
└── retriever/
    ├── retriever.py             # Keyword-overlap retriever (fallback)
    └── embedding_retriever.py   # ChromaDB + Sentence-Transformer (GPU accelerated)
```

**Pipeline retrieval:**
```
User Query → Embed (GPU, ~10ms) → ChromaDB Search (~2ms)
  → Fetch 2x results → Cross-encoder Rerank → Keyword Boost
  → Token Guard (trim if > 2400 tokens) → LLM Generate
```

**Sử dụng từ Python:**
```python
from ai.rag.retriever.embedding_retriever import (
    EmbeddingRetriever, EmbeddingRetrieverConfig, KnowledgeDocument,
)

config = EmbeddingRetrieverConfig(
    model_name="all-MiniLM-L6-v2",      # hoặc "bkai-foundation-models/vietnamese-bi-encoder"
    collection_name="aegisai_knowledge",
    persist_directory="./data/chroma_db",
)
retriever = EmbeddingRetriever(config)

# Thêm document (bắt buộc governance fields)
doc = KnowledgeDocument(
    source_id="my-doc-001", content="Nội dung tài liệu...",
    access_scope="internal", tenant_id="tenant_alpha",
    source_version="v1.0.0", pii_masked=True,
)
retriever.index([doc])

# Tìm kiếm
results = retriever.retrieve(query="câu hỏi", top_k=5,
                             access_scope="internal", tenant_id="tenant_alpha")
```

### 7.2 LLM Inference

```python
from ai.llm.serving.inference import LLMInferenceEngine, LLMInferenceConfig

config = LLMInferenceConfig(
    model_id="Qwen/Qwen2.5-3B-Instruct",
    load_in_4bit=True,
    device_map="auto",          # Tự động map vào GPU
    max_new_tokens=256,
    temperature=0.1,
)
engine = LLMInferenceEngine(config)
engine.load()  # ~5.4GB VRAM với NF4

# Non-streaming
answer = engine.generate(prompt="...", system_prompt="...")

# Streaming (token-by-token)
for token in engine.generate_stream(prompt="...", system_prompt="..."):
    print(token, end="", flush=True)

engine.unload()
```

### 7.3 Orchestrator

```python
from ai.orchestrator.planner import PlannerAgent
from ai.orchestrator.router import RouteEngine
from ai.orchestrator.registry import ToolRegistry
from ai.orchestrator.critic import CriticAgent

# Planner: tạo execution plan
plan = PlannerAgent().build_plan(query="...", intent="contract_issue")

# Router: chọn tools theo intent
tools = RouteEngine().select_tools(intent="contract_issue", tool_mode="auto")
# → ["doc_parse_vlm", "policy_check"]

# ToolRegistry với services thật
registry = ToolRegistry.with_services(
    rag_service=rag_service,
    insight_service=insight_service,
    vlm_service=vlm_service,
)
result = registry.run(tool_name="kb_search", query="...")

# Critic: đánh giá confidence
confidence = CriticAgent().evaluate(citation_count=3, tool_call_count=2, intent_score=0.85)
```

| Tool | Service kết nối | Chức năng thật |
|------|----------------|----------------|
| `kb_search` | RagService | Semantic search ChromaDB |
| `crm_get_account` | InsightService | Phân tích tài khoản |
| `crm_get_pipeline` | — | Pipeline deals (mocked) |
| `ticket_create` | — | Tạo ticket JSON với UUID |
| `policy_check` | — | Kiểm tra RBAC scope |
| `doc_parse_vlm` | VlmService | Phân tích tài liệu |

### 7.4 Intent Classifier

```python
from app.services.intent_service import IntentService

service = IntentService()
result = service.classify("Need contract clause review before renewal")
# → IntentResponse(intent="contract_issue", score=0.75, route_target="contract_vlm_agent")
```

### 7.5 VLM Document Analyzer

```python
from ai.vlm.preprocess.document_preprocessor import preprocess_document
from ai.vlm.inference.analyzer import analyze_document_question

text = preprocess_document("contract.pdf")  # Extract text thật
# → "HỢP ĐỒNG DỊCH VỤ... (nội dung thật từ PDF)"

answer, bbox_refs, confidence = analyze_document_question(
    extracted_text=text,
    question="Điều khoản thanh toán thế nào?",
)
# → LLM Qwen2.5-3B trả lời dựa trên nội dung tài liệu thật
```

---

## 8. Pipelines (Data & Index)

```bash
# Ingestion: tạo dữ liệu CRM + knowledge docs
python -m pipelines.ingestion.run_ingestion
# → artifacts/raw/crm_accounts.json, artifacts/raw/knowledge_docs.json

# Feature Store: tính account health scores
python -m pipelines.feature_store.build_account_signals
# → artifacts/features/account_signals.json

# Indexing: chunk documents → knowledge chunks
python -m pipelines.indexing.build_index
# → artifacts/index/knowledge_chunks.json

# Nightly pipeline: chạy tất cả 3 bước
python -m pipelines.scheduled_jobs.nightly
```

---

## 9. Training (Huấn Luyện)

### 9.1 QLoRA Fine-tuning (LLM)

```bash
python training/llm_sft/train_qlora.py --config training/llm_sft/config/qlora_qwen2.5_3b.yaml
```

**Yêu cầu GPU:** ≥ 12GB VRAM | **Dataset:** `data/training/alpaca_enterprise.jsonl`

**Artifact đầu ra:** LoRA adapter + merged model + `lineage_manifest.json`

### 9.2 Các training module khác

```bash
python training/intent_cls/scripts/train.py       # Intent classifier
python training/vlm_lora/scripts/train.py          # VLM LoRA
python training/distillation/train_distill.py      # Model distillation
python training/compression/benchmark_quant.py     # Quantization benchmark
```

---

## 10. Evaluation (Đánh Giá)

### 10.1 Offline Evaluation

```bash
python -m evaluation.offline.run_offline_eval
# → artifacts/eval/offline_metrics.json
# Đánh giá trên 8 mẫu: intent accuracy, retrieval context recall
```

### 10.2 Release Gate

```bash
python -m evaluation.offline.check_release_gate
# Ngưỡng: intent_f1 ≥ 0.85, rag_grounded ≥ 0.80, vlm_f1 ≥ 0.70, p95 < 3000ms
```

### 10.3 Red-Team

```bash
python -m evaluation.redteam.prompt_injection_suite
```

---

## 11. Testing (Kiểm Thử)

```bash
# Toàn bộ test suite (12 tests, ~30s với GPU)
python -m pytest tests/ -v

# Từng loại
python -m pytest tests/unit/ -v          # 4 tests: intent + insight
python -m pytest tests/integration/ -v    # 7 tests: API endpoints + auth
python -m pytest tests/e2e/ -v           # 1 test: chat flow end-to-end

# Với coverage
python -m pytest tests/ --cov=. --cov-report=html
```

---

## 12. Monitoring & Observability

### 12.1 Prometheus Metrics

| Metric | Type | Mô tả |
|--------|------|-------|
| `http_requests_total` | Counter | Số request HTTP (method/path/status) |
| `http_request_duration_seconds` | Histogram | Phân bố latency |
| `aegis_rag_grounded_rate` | Gauge | Tỉ lệ answer có citation |
| `aegis_intent_route_accuracy` | Gauge | Tỉ lệ intent route đạt ngưỡng |

### 12.2 Grafana

Import dashboard: `infra/monitoring/grafana-dashboard-aegis-overview.json`

---

## 13. Docker & Kubernetes

```bash
# Docker Compose (API + Gateway + Prometheus)
docker compose -f infra/docker/docker-compose.yml up --build

# Kubernetes
kubectl apply -f infra/k8s/api-deployment.yaml
kubectl apply -f infra/k8s/gateway-deployment.yaml

# Terraform
cd infra/terraform && terraform init && terraform apply
```

---

## 14. Cấu Hình Tham Chiếu

### 14.1 Environment Variables (`.env`)

| Variable | Default | Mô tả |
|----------|---------|-------|
| `ENVIRONMENT` | `dev` | `dev`, `staging`, `production` |
| `STRICT_MODE` | `true` | Từ chối trả lời nếu không có citation |
| `AUTH_REQUIRED` | `true` | Bắt buộc auth headers. **Cấm tắt trong production!** |
| `PRELOAD_RAG` | `true` | Preload embedding model khi startup |
| `PRELOAD_LLM` | `true` | Preload LLM khi startup |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Model embedding (có thể đổi sang `bkai-foundation-models/vietnamese-bi-encoder`) |
| `CROSS_ENCODER_MODEL` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Model reranker |
| `DEFAULT_CONTEXT_SCOPE` | `internal` | Phạm vi context mặc định |
| `PORT` | `8080` | Gateway port |
| `PYTHON_API_BASE_URL` | `http://127.0.0.1:8000` | Python API URL cho Gateway |

### 14.2 Production Safety Guard

Hệ thống **từ chối khởi động** (`sys.exit(1)`) nếu:
- `ENVIRONMENT` = `production`/`staging` mà `AUTH_REQUIRED=false`
- `ENVIRONMENT` = `production`/`staging` mà `STRICT_MODE=false`

### 14.3 Model Configuration

| Parameter | Default | Ghi chú |
|-----------|---------|---------|
| Embedding model | `all-MiniLM-L6-v2` | 384-dim, GPU accelerated |
| LLM model | `Qwen/Qwen2.5-3B-Instruct` | 3B params, 4-bit NF4 (~5.4GB VRAM) |
| LLM fallback | `microsoft/Phi-3.5-mini-instruct` | 3.8B params |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cached, fallback: lexical |
| Vector store | ChromaDB (persistent) | `./data/chroma_db/` |
| Chunk size | 800 chars, 100 overlap | Sentence-aware |
| Context per citation | 800 chars | Token guard: 2400 token budget |

---

## 15. Bảo Mật & Best Practices

### 15.1 Authentication

Hiện tại dùng **header-based pseudo-auth** cho development. Production cần:
1. Gateway tích hợp JWT/OIDC (Keycloak, Auth0, Okta)
2. Strip inbound identity headers từ client
3. Inject nội bộ identity headers sau khi JWT verified
4. Bind tenant từ JWT claims

### 15.2 RAG Safety

- Context bọc trong `[RETRIEVED CONTEXT START]...[RETRIEVED CONTEXT END]` boundary
- Mỗi citation wrap trong `<source>` XML tag với relevance score
- System prompt yêu cầu model chỉ trả lời dựa trên context
- Token guard ngăn context window overflow

### 15.3 Governance Metadata

Mỗi document phải có: `source_id`, `tenant_id`, `access_scope`, `source_version`, `pii_masked`, `content_checksum` (SHA256), `ingested_at` (timestamp).

---

## 16. Khắc Phục Sự Cố

### 16.1 CUDA không khả dụng / LLM chạy trên CPU

```bash
# Kiểm tra
python -c "import torch; print(torch.cuda.is_available())"

# Nếu False → cài lại PyTorch CUDA
pip uninstall torch torchvision torchaudio -y
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
```

### 16.2 CUDA out of memory

```bash
# Giảm max_new_tokens trong apps/api-python/app/services/llm_service.py
# hoặc dùng model nhỏ hơn: microsoft/Phi-3.5-mini-instruct
```

### 16.3 ChromaDB không khởi tạo

```bash
rm -rf data/chroma_db/
python -c "from ai.rag.retriever.embedding_retriever import EmbeddingRetriever; EmbeddingRetriever()"
```

### 16.4 Test fail "auth headers required" (401)

```bash
AUTH_REQUIRED=true python -m pytest tests/ -v
```

### 16.5 Import errors

```bash
pip install -e ".[full]"
python -c "import sys; print(sys.path)"  # Cần có '.' và 'apps/api-python'
```

### 16.6 Gateway không kết nối được Python API

```bash
curl http://127.0.0.1:8000/api/v1/health  # Kiểm tra API sống không
```

### 16.7 Document không hiển thị sau upload

Document cũ (trước khi có chunking) vẫn là 1 chunk duy nhất. Xoá và upload lại để áp dụng chunking 800-char mới.

---

## Phụ Lục: Cấu Trúc Thư Mục

```
.
├── ai/                          # AI module library
│   ├── intent/                  # Intent classification
│   ├── llm/                     # LLM inference (streaming, 4-bit quant)
│   ├── orchestrator/            # Planner, Router, ToolRegistry, Critic
│   ├── rag/                     # Chunking, Prompting, Reranker, Retriever
│   └── vlm/                     # VLM inference, evaluators, preprocess
├── apps/
│   ├── api-python/              # FastAPI backend
│   │   └── app/
│   │       ├── core/            # Config, access_control, logging, metrics, dependencies
│   │       ├── routes/          # chat, health, insights, intent, vlm, documents
│   │       ├── schemas/         # Pydantic models
│   │       └── services/        # Chat, Insight, Intent, LLM, RAG, VLM services
│   ├── gateway-node/            # Express gateway (TypeScript)
│   └── web-console/             # React + shadcn/ui + Vite
├── data/
│   ├── chroma_db/               # ChromaDB vector store (persistent)
│   └── training/                # Training datasets (JSONL)
├── docs/                        # Documentation (ADR, api-contracts, architecture, runbooks)
├── evaluation/                  # Offline eval, release gate, online metrics, red-team
├── infra/                       # Docker, K8s, Prometheus, Grafana, Terraform
├── pipelines/                   # Ingestion, feature store, indexing, scheduled jobs
├── tests/                       # Unit, integration, e2e (12 tests)
├── training/                    # QLoRA SFT, distillation, intent cls, VLM LoRA, quant bench
├── artifacts/                   # Generated: eval, features, index, models, benchmarks
├── .env.example
├── pyproject.toml
└── USER_GUIDE.md
```
