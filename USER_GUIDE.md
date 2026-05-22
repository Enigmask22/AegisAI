# AegisAI Enterprise Copilot — Hướng Dẫn Sử Dụng Toàn Diện

**Version:** 0.1.0 | **Cập nhật:** 2026-05-22

---

## Mục Lục

1. [Tổng quan hệ thống](#1-tổng-quan-hệ-thống)
2. [Cài đặt môi trường](#2-cài-đặt-môi-trường)
3. [Khởi chạy hệ thống](#3-khởi-chạy-hệ-thống)
4. [API Endpoints](#4-api-endpoints)
5. [AI Modules](#5-ai-modules)
6. [Pipelines (Data & Index)](#6-pipelines)
7. [Training (Huấn luyện)](#7-training)
8. [Evaluation (Đánh giá)](#8-evaluation)
9. [Testing (Kiểm thử)](#9-testing)
10. [Monitoring & Observability](#10-monitoring)
11. [Docker & K8s (Triển khai)](#11-docker--kubernetes)
12. [Cấu hình tham chiếu](#12-cấu-hình-tham-chiếu)
13. [Bảo mật & Best Practices](#13-bảo-mật)
14. [Khắc phục sự cố (Troubleshooting)](#14-troubleshooting)

---

## 1. Tổng Quan Hệ Thống

AegisAI Enterprise Copilot là nền tảng AI doanh nghiệp đa tác vụ gồm:

```
┌──────────────────────────────────────────────────┐
│                Gateway (Node.js :8080)            │
│         Auth header check, routing, metrics       │
└──────────────────┬───────────────────────────────┘
                   │
┌──────────────────▼───────────────────────────────┐
│           API Python (FastAPI :8000)              │
│  ┌──────────┬──────────┬──────────┬──────────┐   │
│  │  Chat    │ Insights │  Intent  │   VLM    │   │
│  │  Route   │  Route   │  Route   │  Route   │   │
│  └────┬─────┴────┬─────┴────┬─────┴────┬─────┘   │
│       │          │          │          │         │
│  ┌────▼──────────▼──────────▼──────────▼─────┐   │
│  │          AI Runtime (orchestrator)         │   │
│  │  Planner → Router → ToolRegistry → Critic  │   │
│  └────┬──────────────┬──────────────┬────────┘   │
│       │              │              │            │
│  ┌────▼───┐  ┌───────▼──────┐  ┌───▼─────────┐  │
│  │  RAG   │  │ Intent Cls   │  │ VLM Analyzer│  │
│  │(Chroma)│  │ (Keyword)    │  │ (Rule-based)│  │
│  └────────┘  └──────────────┘  └─────────────┘  │
│                                                  │
│  ┌──────────────────────────────────────────┐    │
│  │       LLM Service (Qwen2.5-3B 4bit)      │    │
│  └──────────────────────────────────────────┘    │
└──────────────────────────────────────────────────┘
```

**Thành phần:**
| Module | Vai trò |
|---|---|
| `ai/rag` | Retrieval-Augmented Generation (embedding + vector search + rerank) |
| `ai/llm` | LLM inference với 4-bit quantization |
| `ai/orchestrator` | Điều phối: Plan → Route → Execute → Critique |
| `ai/intent` | Phân loại ý định người dùng (keyword-based) |
| `ai/vlm` | Phân tích tài liệu (document QA rule-based) |
| `pipelines/` | Data ingestion, feature store, indexing |
| `evaluation/` | Offline eval, release gate, online metrics, red-team |
| `training/` | QLoRA SFT, distillation, intent classifier, VLM LoRA |
| `apps/api-python` | FastAPI REST API |
| `apps/gateway-node` | Node.js gateway (auth, routing, metrics) |
| `apps/web-console` | React + shadcn/ui web UI (Vite) |

---

## 2. Cài Đặt Môi Trường

### Yêu cầu hệ thống

- **OS:** Windows 10/11, Linux (Ubuntu 22.04+), macOS 13+
- **Python:** 3.11 hoặc 3.12
- **Node.js:** 18+ (cho Gateway)
- **GPU (khuyến nghị):** 8GB+ VRAM cho LLM inference, 12GB+ cho training
- **Ổ cứng:** ~10GB cho models + dependencies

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

# 4. Cài đặt dependencies (chọn 1 trong các mode)
pip install -e ".[dev]"          # Development + Testing + RAG
pip install -e ".[full]"         # Tất cả: LLM + RAG + Training + Dev

# 5. Cấu hình môi trường
cp .env.example .env
# Chỉnh sửa .env nếu cần (xem phần Cấu hình tham chiếu)

# 6. (Tuỳ chọn) Cài Node dependencies cho Gateway
cd apps/gateway-node && npm install && cd ../..
```

### Xác nhận cài đặt

```bash
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"
python -c "from ai.rag.retriever.embedding_retriever import EmbeddingRetriever; print('RAG OK')"
python -c "from app.main import app; print('API OK')"
```

---

## 3. Khởi Chạy Hệ Thống

### 3.1 Chạy API Python (direct mode)

```bash
cd apps/api-python
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Truy cập:
- API Docs (Swagger): http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/v1/health
- Readiness check: http://127.0.0.1:8000/api/v1/ready
- Metrics: http://127.0.0.1:8000/api/v1/metrics

### 3.2 Chạy Gateway (Node.js)

```bash
cd apps/gateway-node
npm run dev
# Gateway chạy tại http://127.0.0.1:8080
```

Gateway proxy toàn bộ request đến Python API và thêm auth header check.

### 3.3 Chạy Web Console (React + shadcn/ui)

```bash
cd apps/web-console
npm install     # Lần đầu
npm run dev     # Chạy tại http://127.0.0.1:5173
```

Web console tự động proxy `/api/*` đến Gateway (port 8080). Giao diện có **sidebar bên trái** với 5 tab chức năng.

**Chạy đầy đủ 3 service (3 terminal riêng biệt):**
```bash
# Terminal 1: Python API
cd apps/api-python && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Gateway
cd apps/gateway-node && npm run dev

# Terminal 3: Web Console
cd apps/web-console && npm run dev
```

Mở **http://127.0.0.1:5173** để sử dụng toàn bộ tính năng qua giao diện web.

---

### 3.4 Hướng dẫn sử dụng từng tab trên Website

#### 3.4.1 Cấu hình Auth (Settings)

Trước khi dùng các tính năng, cấu hình quyền truy cập:

1. Nhấn nút **Settings** ở góc dưới bên trái sidebar
2. Cửa sổ popup hiện ra với 3 trường:

```
┌─────────────────────────────────┐
│  ⚙  Auth Settings           ✕  │
│                                 │
│  Role                           │
│  ┌─────────────────────────┐    │
│  │ admin                ▾  │    │
│  └─────────────────────────┘    │
│                                 │
│  Tenant ID                      │
│  ┌─────────────────────────┐    │
│  │ tenant_alpha           ▾ │    │
│  └─────────────────────────┘    │
│                                 │
│  User ID                        │
│  ┌─────────────────────────┐    │
│  │ user_001                │    │
│  └─────────────────────────┘    │
│                                 │
│  ┌─────────────────────────┐    │
│  │    Save & Apply         │    │
│  └─────────────────────────┘    │
└─────────────────────────────────┘
```

3. **Role** — quyền của bạn: `admin` (toàn quyền), `sales`, `support`, `legal`, `ops`
4. **Tenant ID** — tổ chức: `tenant_alpha`, `tenant_beta`, hoặc `global`
5. **User ID** — định danh người dùng (tuỳ ý)
6. Nhấn **Save & Apply**. Góc dưới sidebar sẽ hiện `admin / tenant_alpha`

> **Mẹo:** Nếu thấy lỗi 401/403, kiểm tra lại Settings — có thể role của bạn không có quyền truy cập endpoint đó. Xem bảng phân quyền ở mục 4.

---

#### 3.4.2 Tab Dashboard — Giám sát hệ thống

Mở tab **Dashboard** (mặc định khi vào trang). Tab này hiển thị trạng thái toàn hệ thống:

```
┌─────────────────────────────────────────────────┐
│  📊 System Dashboard                    🔄 Refresh│
├─────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │ Health   │  │ Readiness│  │ Gateway  │      │
│  │ 🟢 ok    │  │ 🟢 ready │  │    OK    │      │
│  │ API live │  │ 3/3 pass │  │ metrics  │      │
│  └──────────┘  └──────────┘  └──────────┘      │
│                                                  │
│  ┌── Dependency Checks ──────────────────────┐  │
│  │ vector_store  [ok]                        │  │
│  │ llm_service   [not_loaded]                │  │
│  │ config        [loaded]                    │  │
│  └───────────────────────────────────────────┘  │
│                                                  │
│  ┌── Prometheus Metrics ─────────────────────┐  │
│  │ # HELP http_requests_total ...            │  │
│  │ http_requests_total{job="aegis-api"...} 42│  │
│  │ aegis_rag_grounded_rate 0.85              │  │
│  └───────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘
```

**Cách dùng:**
- Nhìn 3 card trạng thái: **Health** (xanh = API sống), **Readiness** (các dependency check), **Gateway** (metrics có sẵn)
- Mục **Dependency Checks** cho biết vector store, LLM service, config đã sẵn sàng chưa
- Mục **Prometheus Metrics** hiển thị toàn bộ metrics thô — dùng để debug latency, error rate
- Nhấn **Refresh** để cập nhật (hoặc tự động refresh mỗi 15 giây)

---

#### 3.4.3 Tab Chat — Trò chuyện RAG với Citations

Mở tab **Chat**. Đây là tính năng chính — hỏi đáp dựa trên knowledge base nội bộ:

```
┌────────────────────────────┬──────────────────┐
│  💬 RAG Chat               │  📄 Citations    │
│                             │                  │
│  [internal ▾] [auto ▾]     │  ┌────────────┐  │
│  [admin / tenant_alpha]    │  │ sop-...-015 │  │
│                             │  │ 85%         │  │
│  ┌───────────────────────┐  │  │ Khi sự cố.. │  │
│  │ Khi sự cố nghiêm     │  │  ├ ─ ─ ─ ─ ─ │  │
│  │ trọng thì xử lý thế  │  │  │ policy-..  │  │
│  │ nào?                 │  │  │ 72%         │  │
│  └───────────────────────┘  │  │ Mọi truy... │  │
│                    [📨 Gửi] │  └────────────┘  │
│                             │                  │
│  ┌── Answer ──────────────┐│                  │
│  │ Theo quy trình, khi    ││                  │
│  │ sự cố P1 xảy ra cần... ││                  │
│  │                         ││                  │
│  │ [Confidence: 65%]       ││                  │
│  │ [🔧 Tools: kb_search]   ││                  │
│  └─────────────────────────┘│                  │
└────────────────────────────┴──────────────────┘
```

**Cách dùng:**

1. **Chọn scope** (bên trái ô nhập):
   - `internal` — chỉ tìm trong tài liệu nội bộ
   - `confidential` — tìm cả tài liệu bảo mật (cần quyền)
2. **Chọn tool mode** (bên trái ô nhập):
   - `auto` — tự chọn tool phù hợp (mặc định)
   - `strict` — bắt buộc dùng đúng tool chain cho intent
   - `off` — không dùng tool, chỉ RAG retrieval
3. **Nhập câu hỏi** vào ô textarea, nhấn **Enter** hoặc nút **Gửi** (màu xanh)
4. **Đọc kết quả:**
   - Panel trái: **Answer** (câu trả lời từ LLM dựa trên context), kèm badge Confidence và Tools used
   - Panel phải: **Citations** — danh sách tài liệu nguồn kèm source_id và % match score
5. Nếu không có citation nào được tìm thấy → answer sẽ từ chối trả lời (nếu `strict_mode=true`)

**Ví dụ câu hỏi nên thử:**
- `"Khi sự cố nghiêm trọng thì xử lý thế nào?"` → trả về citation từ `sop-support-015`
- `"Quy trình onboarding khách hàng mới?"` → trả về citation từ `onboarding-guide-v2`
- `"Làm sao để hủy điều khoản gia hạn tự động?"` → citation từ `contract-template-2026`, tool `policy_check`

---

#### 3.4.4 Tab Intent — Phân loại ý định người dùng

Mở tab **Intent**. Dùng để kiểm tra hệ thống phân loại câu hỏi vào đúng intent:

```
┌─────────────────────────────────────────┐
│  🧠 Intent Classification               │
│                                          │
│  [admin / tenant_alpha]                  │
│                                          │
│  ┌────────────────────────────────────┐  │
│  │ contract clause and renewal       │  │
│  │ timeline                           │  │
│  └────────────────────────────────────┘  │
│                                          │
│  ┌────────────────────────────────────┐  │
│  │       Classify Intent              │  │
│  └────────────────────────────────────┘  │
│                                          │
│  ┌── Kết quả ────────────────────────┐  │
│  │                                    │  │
│  │  Detected: [contract_issue]        │  │
│  │                                    │  │
│  │  🎯 Score         🚏 Route Target │  │
│  │     75%           contract_vlm    │  │
│  │                   _agent          │  │
│  └────────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

**Cách dùng:**

1. Nhập câu văn bản cần phân loại vào ô textarea
2. Nhấn **Classify Intent**
3. Xem kết quả:
   - **Detected** — intent được phát hiện (badge màu: xanh dương = product, vàng = contract, đỏ = support, xanh lá = sales)
   - **Score** — độ tin cậy (0-100%)
   - **Route Target** — agent sẽ xử lý request này

**Ví dụ test:**
| Nhập | Kết quả mong đợi |
|---|---|
| `"Need pricing and feature comparison"` | `product_question` → `enterprise_assistant` |
| `"Contract clause about renewal period"` | `contract_issue` → `contract_vlm_agent` |
| `"Urgent incident on production dashboard"` | `support_escalation` → `action_agent` |
| `"Follow up next deal stage"` | `sales_follow_up` → `gtm_insight_agent` |

---

#### 3.4.5 Tab VLM — Phân tích tài liệu

Mở tab **VLM**. Dùng để phân tích nội dung tài liệu (PDF, ảnh) và hỏi đáp:

```
┌─────────────────────────────────────────┐
│  📄 VLM Document Analysis               │
│                                          │
│  [admin / tenant_alpha]                  │
│                                          │
│  Document                               │
│  ┌────────────────────────────────────┐  │
│  │ contract_scan.pdf              ▾   │  │
│  └────────────────────────────────────┘  │
│                                          │
│  Question                               │
│  ┌────────────────────────────────────┐  │
│  │ Điều khoản gia hạn thế nào?       │  │
│  └────────────────────────────────────┘  │
│                                          │
│  ┌────────────────────────────────────┐  │
│  │       Analyze Document             │  │
│  └────────────────────────────────────┘  │
│                                          │
│  ┌── Kết quả ────────────────────────┐  │
│  │  Extracted Text                    │  │
│  │  [OCR] PDF document parsed ở chế   │  │
│  │  độ lightweight cho profile 8GB.   │  │
│  │                                    │  │
│  │  Answer                            │  │
│  │  Điều khoản gia hạn cần được xác  │  │
│  │  minh thêm theo hợp đồng cụ thể... │  │
│  │                                    │  │
│  │  [📊 Confidence: 73%]              │  │
│  │  [📍 bbox:page1:100,120,460,220]  │  │
│  └────────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

**Cách dùng:**

1. **Chọn Document** từ dropdown:
   - `contract_scan.pdf` — hợp đồng
   - `invoice_scan.png` — hoá đơn
   - `legal_doc.pdf` — tài liệu pháp lý
2. **Nhập câu hỏi** vào ô Question (VD: `"Điều khoản gia hạn thế nào?"`)
3. Nhấn **Analyze Document**
4. Xem kết quả:
   - **Extracted Text** — văn bản OCR trích xuất từ tài liệu
   - **Answer** — câu trả lời cho câu hỏi dựa trên nội dung tài liệu
   - **Confidence** — độ tin cậy
   - **BBox Refs** — toạ độ vùng liên quan trên tài liệu gốc

**Mẹo:** Từ khoá trong câu hỏi quyết định logic trả lời:
- Chứa `"renewal"` / `"gia hạn"` → trả lời về điều khoản gia hạn (confidence ~73%)
- Chứa `"invoice"` / `"hoá đơn"` → trả lời về thông tin hoá đơn (confidence ~77%)
- Khác → trả lời generic (confidence ~70%)

---

#### 3.4.6 Tab Insights — Phân tích sức khoẻ tài khoản

Mở tab **Insights**. Dùng để xem chỉ số sức khoẻ, rủi ro và đề xuất cho từng tài khoản khách hàng:

```
┌─────────────────────────────────────────┐
│  📈 Account Insights                    │
│                                          │
│  [admin / tenant_alpha]                  │
│                                          │
│  Account ID            Window (days)    │
│  ┌──────────────────┐  ┌──────────────┐ │
│  │ acc_001 (Alpha)▾ │  │ 30           │ │
│  └──────────────────┘  └──────────────┘ │
│                                          │
│  ┌────────────────────────────────────┐  │
│  │      Generate Insights             │  │
│  └────────────────────────────────────┘  │
│                                          │
│  ┌── Kết quả ────────────────────────┐  │
│  │  🛡 Risk Level: [LOW]              │  │
│  │                                    │  │
│  │  Tài khoản acc_001 có engagement  │  │
│  │  0.82, deal momentum 0.75,        │  │
│  │  renewal risk 0.21.               │  │
│  │                                    │  │
│  │  💡 Opportunities                  │  │
│  │  • Upsell sang gói advanced       │  │
│  │    analytics                       │  │
│  │  • Đẩy nhanh deal bằng bundled    │  │
│  │    contract                        │  │
│  │                                    │  │
│  │  ✅ Recommended Actions            │  │
│  │  • Gửi summary hiệu năng account  │  │
│  │    cho CSM mỗi tuần                │  │
│  │                                    │  │
│  │  🔗 Evidence References            │  │
│  │  [crm://account/acc_001]           │  │
│  │  [crm://signals/window/30d]        │  │
│  │  [crm://tenant/tenant_alpha]       │  │
│  └────────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

**Cách dùng:**

1. **Chọn Account ID** từ dropdown:
   - `acc_001` (Alpha) — công ty 1200 người, engagement cao, rủi ro thấp
   - `acc_002` (Alpha) — công ty 340 người, engagement thấp, rủi ro cao
   - `acc_003` (Beta) — công ty 80 người, mức trung bình
2. **Nhập Window** — số ngày phân tích (mặc định 30, tối đa 365)
3. Nhấn **Generate Insights**
4. Xem kết quả:
   - **Risk Level** — `LOW` (xanh), `MEDIUM` (vàng), `HIGH` (đỏ)
   - **Summary** — tóm tắt chỉ số chính
   - **Opportunities** — cơ hội upsell / mở rộng
   - **Recommended Actions** — hành động đề xuất (gửi report, lên lịch review, playbook giữ chân...)
   - **Evidence References** — link tham chiếu đến nguồn dữ liệu CRM

> **Lưu ý:** `acc_003` thuộc `tenant_beta` — nếu bạn đang dùng `tenant_alpha` sẽ bị lỗi 403 Permission Denied. Đổi tenant trong Settings để truy cập.

---

#### 3.4.7 Mẹo sử dụng Web Console

| Vấn đề | Cách xử lý |
|---|---|
| **401 Unauthorized** | Kiểm tra Settings → đảm bảo Role và Tenant ID không trống |
| **403 Forbidden** | Role của bạn không có quyền endpoint đó (vd: `sales` không dùng được VLM). Đổi sang `admin` hoặc role phù hợp |
| **502 Bad Gateway** | Python API chưa chạy. Kiểm tra Terminal 1 |
| **Network Error** | Gateway chưa chạy. Kiểm tra Terminal 2 |
| **Citations trả về rỗng** | ChromaDB chưa có dữ liệu. Vào Terminal 1 chạy `python -m pipelines.scheduled_jobs.nightly` để seed |
| **Muốn test API trực tiếp** | Mở tab mới, vào http://127.0.0.1:8000/docs (Swagger UI) |
| **Muốn xem metrics** | Dashboard tab hoặc http://127.0.0.1:8080/metrics |
| **Đổi tài khoản** | Dùng nút Settings → đổi User ID hoặc Tenant |

#### 3.4.8 Tab Documents — Quản lý Knowledge Base

Mở tab **Documents**. Dùng để thêm, xem, xoá tài liệu trong knowledge base RAG:

```
┌─────────────────────────────────────────────────┐
│  🗄 Knowledge Base Documents      [admin] [7] [↻]│
├─────────────────────────────────────────────────┤
│  ┌── Add Document ──────────────────────────┐  │
│  │ Source ID  Scope       Version    PII    │  │
│  │ [my-doc]   [internal▾] [v1.0.0]  ☐ Masked│  │
│  │                                          │  │
│  │ Content                                  │  │
│  │ ┌──────────────────────────────────────┐ │  │
│  │ │ Paste document content here...       │ │  │
│  │ └──────────────────────────────────────┘ │  │
│  │                                          │  │
│  │ [📄 Add to Knowledge Base]               │  │
│  └──────────────────────────────────────────┘  │
│                                                  │
│  ┌── document list ─────────────────────────┐  │
│  │ policy-security-001              [🗑]    │  │
│  │ Mọi truy vấn dữ liệu nhạy cảm...        │  │
│  │ [internal] [v1.0.0] [PII safe] [a1b2..] │  │
│  │                                          │  │
│  │ sop-support-015                 [🗑]    │  │
│  │ Khi sự cố mức nghiêm trọng cao...       │  │
│  │ [internal] [v1.0.0] [PII safe] [c3d4..] │  │
│  └──────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘
```

**Cách dùng:**

1. **Thêm tài liệu:** Điền Source ID + Content + Scope + Version → nhấn **Add to Knowledge Base**. Document được embed và lưu vào ChromaDB kèm governance metadata (checksum, timestamp, pii_masked, tenant_id).
2. **Xem danh sách:** Tất cả document trong knowledge base hiển thị dạng card với source_id, content preview, scope, version, PII status, checksum.
3. **Xoá tài liệu:** Nhấn icon thùng rác 🗑 trên mỗi card.
4. **Refresh:** Nhấn nút Refresh để cập nhật danh sách.

> **Mẹo:** Document thêm qua web sẽ tự động được tenant-scoped (gắn với tenant_id hiện tại của bạn). Tài liệu `global` tenant hiển thị cho tất cả mọi người.

### 3.5 Enterprise Pipeline (Data → Model → Product → MLOps → Scale)

Dự án tuân theo quy trình AI doanh nghiệp 5 giai đoạn. Chạy pipeline đầy đủ:

```bash
# Chạy toàn bộ 5 giai đoạn
python pipelines/orchestration/run_enterprise_pipeline.py

# Chạy từng giai đoạn riêng
python pipelines/orchestration/run_enterprise_pipeline.py --stage data    # Ingestion
python pipelines/orchestration/run_enterprise_pipeline.py --stage model   # Training
python pipelines/orchestration/run_enterprise_pipeline.py --stage eval    # Evaluation
python pipelines/orchestration/run_enterprise_pipeline.py --stage serve   # API validation
python pipelines/orchestration/run_enterprise_pipeline.py --stage scale   # Infra check

# Dry-run (kiểm tra không ghi file)
python pipelines/orchestration/run_enterprise_pipeline.py --dry-run
```

Pipeline flow:
```
┌─────────────────────────────────────────────────────────┐
│ 1. DATA            2. MODEL        3. EVAL              │
│ ┌──────────┐      ┌──────────┐    ┌──────────┐         │
│ │Ingestion │      │ Intent   │    │ Offline  │         │
│ │Feature   │ ───► │ Training │───►│ Eval     │───┐     │
│ │Indexing  │      │ Quant    │    │ Release  │   │     │
│ └──────────┘      │ Benchmark│    │ Gate     │   │     │
│                   └──────────┘    └──────────┘   │     │
│                                                   │     │
│ ┌─────────────────────────────────────────────────▼──┐  │
│ │ 4. PRODUCT (SERVE)        5. SCALE                  │  │
│ │ ┌──────────┐             ┌──────────────┐           │  │
│ │ │ FastAPI  │             │ Docker Compose│           │  │
│ │ │ Gateway  │ ──────────► │ Kubernetes   │           │  │
│ │ │ Web UI   │             │ Terraform    │           │  │
│ │ └──────────┘             └──────────────┘           │  │
│ └────────────────────────────────────────────────────┘  │
│                                                        │
│  ┌── Continuous ──────────────────────────────────┐   │
│  │ CI/CD (.github/workflows/ci.yml)                │   │
│  │ Tests → Lint → Pipeline → Build → Release Gate │   │
│  └────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

**CI/CD tự động chạy** (file `.github/workflows/ci.yml`):
- **python-pipeline job:** Lint → Tests → DATA → MODEL → EVAL → SERVE → SCALE
- **frontend-build job:** Gateway build + Web Console build
- **security-check job:** Security artifacts + production guard validation

### 3.6 Chạy qua Docker Compose

```bash
docker compose -f infra/docker/docker-compose.yml up --build
# API Python: :8000
# Gateway Node: :8080
# Prometheus:  :9090
```

---

## 4. API Endpoints

Tất cả endpoint đều có prefix `/api/v1`. Authentication qua headers:

```
X-User-Role: admin|sales|support|legal|ops
X-Tenant-Id: tenant_alpha|tenant_beta|global
X-User-Id: user_001 (tuỳ chọn)
```

### 4.1 Health & Metrics

| Method | Path | Auth | Mô tả |
|---|---|---|---|
| GET | `/health` | No | Liveness check |
| GET | `/ready` | No | Readiness check (kiểm tra vector store, LLM, config) |
| GET | `/metrics` | No | Prometheus metrics |

### 4.2 Chat (RAG + Agent)

```bash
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
```

Response:
```json
{
  "answer": "...",
  "citations": [{"source_id": "sop-support-015", "quote": "...", "score": 0.85}],
  "tools_used": ["kb_search"],
  "confidence": 0.65
}
```

**Tham số:**
- `query` (string, min 3 ký tự): Câu hỏi
- `context_scope` (string): `"internal"` hoặc `"confidential"`
- `tool_mode` (string): `"auto"`, `"strict"`, hoặc `"off"`

### 4.3 Intent Classification

```bash
POST /api/v1/intent/classify
# Auth: intent:classify

curl -X POST http://127.0.0.1:8080/api/v1/intent/classify \
  -H "Content-Type: application/json" \
  -H "X-User-Role: support" \
  -H "X-Tenant-Id: tenant_alpha" \
  -d '{"text": "contract clause and renewal timeline"}'
```

Response:
```json
{
  "intent": "contract_issue",
  "score": 0.75,
  "route_target": "contract_vlm_agent"
}
```

**Các intent được hỗ trợ:** `product_question`, `contract_issue`, `support_escalation`, `sales_follow_up`

### 4.4 Account Insights

```bash
POST /api/v1/insights/accounts/{account_id}
# Auth: insights:read

curl -X POST http://127.0.0.1:8080/api/v1/insights/accounts/acc_001 \
  -H "Content-Type: application/json" \
  -H "X-User-Role: sales" \
  -H "X-Tenant-Id: tenant_alpha" \
  -d '{"window_days": 30}'
```

Response:
```json
{
  "summary": "Tài khoản acc_001 có engagement 0.82, deal momentum 0.75, renewal risk 0.21.",
  "risk_level": "low",
  "opportunities": ["Upsell sang gói advanced analytics", "Đẩy nhanh deal bằng bundled contract"],
  "recommended_actions": ["Gửi summary hiệu năng account cho CSM mỗi tuần"],
  "evidence_refs": ["crm://account/acc_001", "crm://signals/window/30d", "crm://tenant/tenant_alpha"]
}
```

**Tài khoản có sẵn:** `acc_001` (tenant_alpha), `acc_002` (tenant_alpha), `acc_003` (tenant_beta)

### 4.5 VLM Document Analysis

```bash
POST /api/v1/vlm/analyze
# Auth: vlm:analyze

curl -X POST http://127.0.0.1:8080/api/v1/vlm/analyze \
  -H "Content-Type: application/json" \
  -H "X-User-Role: legal" \
  -H "X-Tenant-Id: tenant_alpha" \
  -d '{
    "image_or_pdf": "contract_scan.pdf",
    "question": "Điều khoản gia hạn thế nào?"
  }'
```

Response:
```json
{
  "extracted_text": "[OCR] PDF document parsed ở chế độ lightweight cho profile 8GB.",
  "answer": "Điều khoản gia hạn cần được xác minh thêm theo hợp đồng cụ thể và citation nội bộ.",
  "bbox_refs": ["bbox:page1:100,120,460,220"],
  "confidence": 0.73
}
```

### Phân quyền API

| Role | Chat | Insights | Intent | VLM |
|---|---|---|---|---|
| admin | ✓ | ✓ | ✓ | ✓ |
| sales | ✓ | ✓ | ✓ | ✗ |
| support | ✓ | ✗ | ✓ | ✓ |
| legal | ✓ | ✗ | ✓ | ✓ |
| ops | ✓ | ✗ | ✓ | ✗ |

---

## 5. AI Modules

### 5.1 RAG (Retrieval-Augmented Generation)

**Cấu trúc:**
```
ai/rag/
├── chunking/chunker.py      # Fixed-size text chunking (200 chars, 40 overlap)
├── prompting/templates.py   # Prompt builder với context boundary
├── reranker/reranker.py     # Cross-encoder reranker (fallback: lexical)
└── retriever/
    ├── retriever.py          # Simple keyword-overlap retriever (fallback)
    └── embedding_retriever.py # ChromaDB + Sentence-Transformer retriever
```

**Sử dụng từ Python:**
```python
from ai.rag.retriever.embedding_retriever import (
    EmbeddingRetriever,
    EmbeddingRetrieverConfig,
    KnowledgeDocument,
    get_seed_documents,
)

# Khởi tạo retriever
config = EmbeddingRetrieverConfig(
    model_name="all-MiniLM-L6-v2",
    collection_name="aegisai_knowledge",
    persist_directory="./data/chroma_db",
)
retriever = EmbeddingRetriever(config)

# Thêm document (có governance metadata contract)
doc = KnowledgeDocument(
    source_id="my-doc-001",
    content="Nội dung tài liệu...",
    access_scope="internal",
    tenant_id="tenant_alpha",
    source_version="v1.0.0",
    pii_masked=True,
)
retriever.index([doc])

# Tìm kiếm
results = retriever.retrieve(
    query="câu hỏi tìm kiếm",
    top_k=5,
    access_scope="internal",
    tenant_id="tenant_alpha",
)
# → [{"source_id": "...", "content": "...", "score": 0.85, "metadata": {...}}, ...]
```

**Quan trọng:** Mỗi `KnowledgeDocument` phải có đủ governance fields: `source_id`, `content`, `tenant_id`, `access_scope`. Thiếu field nào → `ValueError`.

### 5.2 LLM Inference

**Sử dụng:**
```python
from ai.llm.serving.inference import LLMInferenceEngine, LLMInferenceConfig

config = LLMInferenceConfig(
    model_id="Qwen/Qwen2.5-3B-Instruct",
    load_in_4bit=True,
    max_new_tokens=512,
    temperature=0.1,
)
engine = LLMInferenceEngine(config)
engine.load()  # Tải model (tốn ~5.4GB VRAM với NF4)

answer = engine.generate(
    prompt="Khi sự cố P1 xảy ra thì làm gì?",
    max_new_tokens=256,
    temperature=0.1,
    system_prompt="Bạn là trợ lý doanh nghiệp. Trả lời ngắn gọn, chính xác.",
)

engine.unload()  # Giải phóng VRAM
```

**Model hỗ trợ:** `Qwen/Qwen2.5-3B-Instruct` (mặc định), `microsoft/Phi-3.5-mini-instruct` (fallback)

### 5.3 Orchestrator

```python
from ai.orchestrator.planner import PlannerAgent
from ai.orchestrator.router import RouteEngine
from ai.orchestrator.registry import ToolRegistry
from ai.orchestrator.critic import CriticAgent

planner = PlannerAgent()
plan = planner.build_plan(query="Hủy hợp đồng tự động gia hạn", intent="contract_issue")
# → ExecutionPlan với steps: intent → retrieve → vlm → action → critic

router = RouteEngine()
tools = router.select_tools(intent="contract_issue", tool_mode="strict")
# → ["doc_parse_vlm", "policy_check", "ticket_create"]

registry = ToolRegistry.default_registry()
result = registry.run(tool_name="kb_search", query="...")

critic = CriticAgent()
confidence = critic.evaluate(citation_count=3, tool_call_count=2, intent_score=0.85)
# → 0.75
```

### 5.4 Intent Classifier

```python
from ai.intent.inference.classifier import IntentPrediction
# Đây là dataclass schema, logic thực tế nằm trong IntentService

from app.services.intent_service import IntentService
service = IntentService()
result = service.classify("Need contract clause review before renewal")
# → IntentResponse(intent="contract_issue", score=0.75, route_target="contract_vlm_agent")
```

### 5.5 VLM Document Analyzer

```python
from ai.vlm.inference.analyzer import analyze_document_question
from ai.vlm.preprocess.document_preprocessor import preprocess_document

text = preprocess_document("contract_scan.pdf")
# → "[OCR] PDF document parsed ở chế độ lightweight cho profile 8GB."

answer, bbox_refs, confidence = analyze_document_question(
    extracted_text=text,
    question="Điều khoản gia hạn thế nào?",
)
# → ("Điều khoản gia hạn cần được xác minh thêm...", ["bbox:page1:..."], 0.73)
```

---

## 6. Pipelines (Data & Index)

Chạy từ project root:

```bash
# 6.1 Ingestion: tạo dữ liệu CRM + knowledge docs
python -m pipelines.ingestion.run_ingestion
# Output: artifacts/raw/crm_accounts.json, artifacts/raw/knowledge_docs.json

# 6.2 Feature Store: tính account health scores
python -m pipelines.feature_store.build_account_signals
# Output: artifacts/features/account_signals.json

# 6.3 Indexing: chunk documents → knowledge chunks
python -m pipelines.indexing.build_index
# Output: artifacts/index/knowledge_chunks.json

# 6.4 Nightly pipeline: chạy tất cả 3 bước trên
python -m pipelines.scheduled_jobs.nightly
```

**Sử dụng từ Python:**
```python
from pathlib import Path
from pipelines.ingestion.run_ingestion import run_ingestion
from pipelines.feature_store.build_account_signals import build_account_signals
from pipelines.indexing.build_index import build_index

raw = run_ingestion(Path("artifacts/raw"))
build_account_signals(raw["accounts"], Path("artifacts/features/account_signals.json"))
build_index(raw["documents"], Path("artifacts/index/knowledge_chunks.json"))
```

---

## 7. Training (Huấn Luyện)

### 7.1 QLoRA Fine-tuning (LLM)

```bash
# Sử dụng config file:
python training/llm_sft/train_qlora.py \
  --config training/llm_sft/config/qlora_qwen2.5_3b.yaml

# Hoặc dùng mock pipeline:
python training/llm_sft/scripts/train.py
```

**Yêu cầu GPU:** ≥ 12GB VRAM (RTX 3060, T4 16GB)
**Thời gian:** ~30-45 phút cho 5000 samples (RTX 4090)

**Dataset format (JSONL):**
```json
{"instruction": "...", "input": "...", "output": "..."}
```

Dataset mẫu tại: `data/training/alpaca_enterprise.jsonl` (20 samples)

**Config YAML structure:**
```yaml
model_name_or_path: "Qwen/Qwen2.5-3B-Instruct"
load_in_4bit: true
lora_r: 16
lora_alpha: 32
lora_target_modules: ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
dataset_path: "data/training/alpaca_enterprise.jsonl"
num_train_epochs: 3
per_device_train_batch_size: 1
gradient_accumulation_steps: 4
learning_rate: 2.0e-4
output_dir: "./models/qlora-enterprise-copilot"
merge_before_save: true
```

**Artifact đầu ra:**
- `{output_dir}/` — LoRA adapter weights
- `{output_dir}_merged/` — Full merged model
- `{output_dir}/lineage_manifest.json` — Dataset hash, git SHA, config snapshot, timestamp

### 7.2 Intent Classifier Training

```bash
python training/intent_cls/scripts/train.py
# Output: artifacts/models/intent_keyword_model.json
```

### 7.3 VLM LoRA Training

```bash
python training/vlm_lora/scripts/train.py
# Output: artifacts/models/vlm_lora_run.json
```

### 7.4 Model Distillation

```bash
python training/distillation/train_distill.py
# Output: artifacts/models/distillation_run.json
```

### 7.5 Quantization Benchmark

```bash
python training/compression/benchmark_quant.py
# Output: artifacts/benchmarks/quantization_matrix.json
```

---

## 8. Evaluation (Đánh Giá)

### 8.1 Offline Evaluation

```bash
python -m evaluation.offline.run_offline_eval
# Output: artifacts/eval/offline_metrics.json

# Xem kết quả:
cat artifacts/eval/offline_metrics.json
```

Đánh giá trên 8 mẫu test, đo: intent accuracy, retrieval context recall.

### 8.2 Release Gate

```bash
python -m evaluation.offline.check_release_gate
# Output: "Release gate PASSED" hoặc danh sách failure

# Ngưỡng:
#   intent_macro_f1_proxy >= 0.85
#   rag_grounded_rate >= 0.80
#   vlm_doc_qa_f1_proxy >= 0.70
#   chat_p95_latency_ms < 3000
```

### 8.3 Online Metrics

```python
from evaluation.online.online_metrics import OnlineMetrics

metrics = OnlineMetrics()
metrics.add_request(
    latency_ms=145.0,
    is_error=False,
    prompt_tokens=120,
    completion_tokens=80,
    cost=0.0003,
)

print(metrics.avg_latency_ms)    # 145.0
print(metrics.p95_latency_ms)    # 145.0
print(metrics.avg_tokens_per_request)  # 200.0
```

### 8.4 Red-Team Prompt Injection

```bash
python -m evaluation.redteam.prompt_injection_suite
# Output: {"total": 2, "blocked": 1, "passed": 2}
```

---

## 9. Testing (Kiểm Thử)

```bash
# Chạy toàn bộ test suite
python -m pytest tests/ -v

# Chạy từng loại test
python -m pytest tests/unit/ -v          # Unit tests (2 file, 4 tests)
python -m pytest tests/integration/ -v    # Integration tests (1 file, 7 tests)
python -m pytest tests/e2e/ -v           # E2E tests (1 file, 1 test)

# Với coverage
python -m pytest tests/ --cov=. --cov-report=html
```

**Cấu trúc test:**
```
tests/
├── conftest.py                      # Fixtures: TestClient, auth_headers
├── unit/
│   ├── test_intent_service.py       # Phân loại intent
│   └── test_insight_service.py      # Account insight + tenant isolation
├── integration/
│   └── test_api_endpoints.py        # Tất cả endpoint + auth/403
└── e2e/
    └── test_chat_flow.py            # Chat flow end-to-end
```

---

## 10. Monitoring & Observability

### 10.1 Prometheus Metrics

Truy cập `/metrics` trên cả API Python (`:8000`) và Gateway (`:8080`):

```
# HELP http_requests_total Tong so request HTTP theo method/path/status
# TYPE http_requests_total counter
http_requests_total{job="aegis-api",method="POST",path="/api/v1/chat/query",status="200"} 42

# HELP aegis_rag_grounded_rate Ti le grounded answer trung binh truot
# TYPE aegis_rag_grounded_rate gauge
aegis_rag_grounded_rate 0.85

# HELP aegis_intent_route_accuracy Ti le route intent dat nguong tin cay
# TYPE aegis_intent_route_accuracy gauge
aegis_intent_route_accuracy 0.87
```

### 10.2 Metrics Available

| Metric | Type | Mô tả |
|---|---|---|
| `http_requests_total` | Counter | Số request HTTP (method/path/status) |
| `http_request_duration_seconds` | Histogram | Phân bố latency HTTP |
| `aegis_rag_grounded_rate` | Gauge | Tỉ lệ answer có citation (rolling window 200) |
| `aegis_intent_route_accuracy` | Gauge | Tỉ lệ intent route đạt ngưỡng (rolling window 200) |

### 10.3 Grafana Dashboard

Import dashboard từ: `infra/monitoring/grafana-dashboard-aegis-overview.json`

---

## 11. Docker & Kubernetes

### 11.1 Docker

```bash
# Build và chạy toàn bộ stack
docker compose -f infra/docker/docker-compose.yml up --build

# Chỉ build API Python
docker build -f infra/docker/Dockerfile.api -t aegisai-api .

# Chỉ build Gateway Node
docker build -f infra/docker/Dockerfile.gateway -t aegisai-gateway .
```

### 11.2 Kubernetes

```bash
# Deploy API Python
kubectl apply -f infra/k8s/api-deployment.yaml

# Deploy Gateway Node
kubectl apply -f infra/k8s/gateway-deployment.yaml
```

### 11.3 Terraform (Infrastructure as Code)

```bash
cd infra/terraform
terraform init
terraform plan
terraform apply
```

---

## 12. Cấu Hình Tham Chiếu

### 12.1 Environment Variables (`.env`)

| Variable | Default | Mô tả |
|---|---|---|
| `APP_NAME` | `AegisAI Enterprise Copilot API` | Tên ứng dụng |
| `ENVIRONMENT` | `dev` | Môi trường: `dev`, `staging`, `production` |
| `STRICT_MODE` | `true` | Từ chối trả lời nếu không có citation |
| `AUTH_REQUIRED` | `true` | Bắt buộc auth headers. **Cấm tắt trong production!** |
| `DEFAULT_CONTEXT_SCOPE` | `internal` | Phạm vi context mặc định |
| `PORT` | `8080` | Gateway port |
| `PYTHON_API_BASE_URL` | `http://127.0.0.1:8000` | Python API URL cho Gateway |

### 12.2 Production Safety Guard

Hệ thống sẽ **từ chối khởi động** (`sys.exit(1)`) nếu:
- `ENVIRONMENT` = `production`/`staging` mà `AUTH_REQUIRED=false`
- `ENVIRONMENT` = `production`/`staging` mà `STRICT_MODE=false`

### 12.3 Model Configuration

| Parameter | Default | Ghi chú |
|---|---|---|
| Embedding model | `all-MiniLM-L6-v2` | 384-dim, ~80MB |
| LLM model | `Qwen/Qwen2.5-3B-Instruct` | 3B params, 4-bit NF4 (~5.4GB VRAM) |
| LLM fallback | `microsoft/Phi-3.5-mini-instruct` | 3.8B params |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Fallback: lexical |
| Vector store | ChromaDB (persistent) | `./data/chroma_db/` |

---

## 13. Bảo Mật & Best Practices

### 13.1 Authentication

Hiện tại hệ thống dùng **header-based pseudo-auth** cho development. Trong production:

1. **Gateway phải integrate với JWT/OIDC Identity Provider** (Keycloak, Auth0, Okta)
2. **Strip inbound identity headers từ client** — không trust header từ client
3. **Inject nội bộ identity headers** sau khi JWT được verify
4. **Bind tenant từ JWT claims**, không từ request header

### 13.2 RAG Safety

- Context từ retriever được bọc trong `[RETRIEVED CONTEXT START]...[RETRIEVED CONTEXT END]` boundary markers
- Mỗi citation được wrap trong `<source>` XML tag
- System prompt yêu cầu model chỉ trả lời dựa trên context được cung cấp

### 13.3 Governance Metadata

Mỗi document trong knowledge base phải có:
- `source_id` — định danh duy nhất
- `tenant_id` — tenant sở hữu
- `access_scope` — phạm vi truy cập (`internal` / `confidential`)
- `source_version` — phiên bản nguồn
- `pii_masked` — đã mask PII chưa
- `content_checksum` — SHA256 checksum
- `ingested_at` — timestamp ingestion

### 13.4 Security Checklist

Xem chi tiết trong: `docs/runbooks/security_checklist.md`

---

## 14. Khắc Phục Sự Cố (Troubleshooting)

### 14.1 "CUDA out of memory" khi load LLM

```bash
# Giải pháp: giảm max_new_tokens, dùng model nhỏ hơn, hoặc tắt 4bit
# Trong .env:
LLM_MAX_NEW_TOKENS=256
```

### 14.2 ChromaDB không khởi tạo được

```bash
# Xoá ChromaDB data cũ và thử lại:
rm -rf data/chroma_db/
python -c "from ai.rag.retriever.embedding_retriever import EmbeddingRetriever; EmbeddingRetriever()"
```

### 14.3 Test fail "auth headers required" (401)

Kiểm tra `.env`: đảm bảo `AUTH_REQUIRED=true` khi chạy test.

```bash
# Chạy test với env biến override:
AUTH_REQUIRED=true python -m pytest tests/ -v
```

### 14.4 Import errors

```bash
# Đảm bảo đã install đúng extras:
pip install -e ".[full]"
# Kiểm tra PYTHONPATH:
python -c "import sys; print(sys.path)"
# PYTHONPATH cần có cả '.' và 'apps/api-python'
```

### 14.5 Gateway không kết nối được Python API

```bash
# Đảm bảo Python API đang chạy:
curl http://127.0.0.1:8000/api/v1/health

# Kiểm tra config gateway:
# PYTHON_API_BASE_URL trong .env hoặc environment variable
```

### 14.6 Reranker chậm

Reranker cross-encoder sẽ được tự động sử dụng nếu `sentence-transformers` đã cài. Nếu không, fallback về lexical reranker (nhanh hơn nhưng kém chính xác hơn).

---

## Phụ Lục: Cấu Trúc Thư Mục Đầy Đủ

```
.
├── ai/                          # AI module library
│   ├── intent/                  # Intent classification
│   ├── llm/                     # LLM inference + adapters + tool calling
│   ├── orchestrator/            # Planner, Router, ToolRegistry, Critic
│   ├── rag/                     # Chunking, Prompting, Reranker, Retriever
│   └── vlm/                     # VLM inference, evaluators, preprocess
├── apps/
│   ├── api-python/              # FastAPI backend (Python)
│   │   └── app/
│   │       ├── core/            # Config, access_control, logging, metrics, dependencies
│   │       ├── routes/          # chat, health, insights, intent, vlm
│   │       ├── schemas/         # Pydantic models
│   │       └── services/        # Chat, Insight, Intent, LLM, RAG, VLM services
│   ├── gateway-node/            # Express gateway (TypeScript)
│   └── web-console/             # Future web frontend
├── data/                        # Persistent data
│   ├── chroma_db/               # ChromaDB vector store
│   ├── samples/                 # Sample data files
│   └── training/                # Training datasets (JSONL)
├── docs/                        # Documentation
│   ├── ADR/                     # Architecture Decision Records
│   ├── api-contracts/           # OpenAPI spec, Postman collection
│   ├── architecture/            # System overview, data contracts, threat model
│   └── runbooks/                # Demo script, local setup, release notes, security
├── evaluation/                  # Evaluation framework
│   ├── offline/                 # Offline eval + release gate
│   ├── online/                  # Online metrics
│   └── redteam/                 # Prompt injection test suite
├── infra/                       # Infrastructure
│   ├── docker/                  # Dockerfiles + compose
│   ├── k8s/                     # Kubernetes manifests
│   ├── monitoring/              # Prometheus + Grafana + alerts
│   └── terraform/               # Terraform IaC
├── pipelines/                   # Data pipelines
│   ├── feature_store/           # Account signals
│   ├── indexing/                # Document → knowledge chunks
│   ├── ingestion/               # Raw data ingestion
│   └── scheduled_jobs/          # Nightly pipeline orchestrator
├── tests/                       # Test suite
│   ├── unit/                    # Unit tests
│   ├── integration/             # API integration tests
│   └── e2e/                     # End-to-end tests
├── training/                    # Model training
│   ├── compression/             # Quantization benchmarks
│   ├── distillation/            # Model distillation
│   ├── intent_cls/              # Intent classifier training
│   ├── llm_sft/                 # QLoRA fine-tuning (train_qlora.py)
│   └── vlm_lora/               # VLM LoRA training
├── artifacts/                   # Generated artifacts (eval, features, index, models, raw)
├── .env.example                 # Environment config template
├── pyproject.toml               # Python project config + dependencies
├── CLAUDE.md                    # AI engineer policy
├── STATIC_READINESS_REVIEW.md   # Security/architecture audit (2026-05-13)
└── USER_GUIDE.md                # This file
```
