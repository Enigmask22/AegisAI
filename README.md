# AegisAI Enterprise Copilot — Full-Stack AI Platform with Agentic RAG

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/pytorch-2.3+-red.svg" alt="PyTorch">
  <img src="https://img.shields.io/badge/transformers-4.44+-yellow.svg" alt="Transformers">
  <img src="https://img.shields.io/badge/peft-0.12+-FF6F00.svg" alt="PEFT">
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688.svg" alt="FastAPI">
  <img src="https://img.shields.io/badge/ChromaDB-0.5+-blueviolet.svg" alt="ChromaDB">
  <img src="https://img.shields.io/badge/Docker-ready-2496ED.svg" alt="Docker">
  <img src="https://img.shields.io/badge/Kubernetes-ready-326CE5.svg" alt="Kubernetes">
  <img src="https://img.shields.io/badge/Terraform-ready-7B42BC.svg" alt="Terraform">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License">
</p>

> **Production-grade enterprise AI platform** combining **LLM**, **VLM**, **Agentic RAG**, **Intent Routing**, and **MLOps lifecycle**.
> Built to simulate real-world enterprise AI systems: from data ingestion, model fine-tuning, and evaluation
> to containerized deployment with full observability — all runnable on a single RTX 4060 8GB GPU.

---

## Highlights

- **4 AI Microservices** — LLM chat, VLM document analysis, Intent classification, and Agentic RAG with tool integration
- **Multi-Agent Orchestration** — planner, retriever, insight, contract/VLM, action, and critic agents with guardrails
- **Enterprise-Grade RAG** — hybrid chunking (semantic + fixed), Sentence-Transformer embeddings, ChromaDB vector store, hybrid search, reranking, and grounded answer generation
- **LLM Fine-tuning Pipeline** — QLoRA (NF4 + double quantization) for domain instruction and tool use, config-driven training with TRL/SFTTrainer
- **VLM Document Intelligence** — extract content from PDF scans, screenshots, and forms; OCR-aware preprocessor to reduce hallucination
- **Intent Routing Engine** — lightweight SLM/BERT classifier routes user queries to the correct agent or tool
- **Full MLOps Lifecycle** — DVC for dataset versioning, MLflow for experiment tracking, CI/CD with GitHub Actions, canary model rollout, and Prometheus/Grafana observability
- **Hardware-Adaptive** — optimized for RTX 4060 8GB with 4‑bit quantization, QLoRA adapters, async batching, and seamless upgrade path to multi‑GPU vLLM serving
- **Production Observability** — structured logging (structlog), OpenTelemetry tracing, Prometheus metrics, Grafana dashboards, and alerting rules

---

## Architecture Overview

### High-Level Components

| Layer               | Components                                                                                                 | Description                                       |
| :------------------ | :--------------------------------------------------------------------------------------------------------- | :------------------------------------------------ |
| **Data**            | CRM DB, Document Store, Ticketing System, Object Storage                                                   | Enterprise data sources                           |
| **Feature & Index** | ETL Pipelines, Embedding Index, Metadata Store                                                             | Scheduled ingestion and vector indexing           |
| **AI Runtime**      | LLM Service, VLM Service, Intent Classifier, RAG Retriever, Agent Orchestrator                             | Model inference and reasoning                     |
| **Application**     | Insights API, Chat API, Document Analysis API                                                              | FastAPI REST endpoints with multi-tenant security |
| **Ops**             | MLflow (model registry), DVC (dataset versioning), Prometheus/Grafana (monitoring), GitHub Actions (CI/CD) | Production lifecycle management                   |

### Agent Roles

| Agent                  | Responsibility                                       |
| :--------------------- | :--------------------------------------------------- |
| **Planner Agent**      | Decomposes user requests into sub-tasks              |
| **Retriever Agent**    | Fetches context with role‑based access control       |
| **Insight Agent**      | Analyzes CRM signals and generates business insights |
| **Contract/VLM Agent** | Processes documents, images, and screenshots         |
| **Action Agent**       | Creates tasks, tickets, or suggests next actions     |
| **Critic Agent**       | Validates grounding and policy compliance            |

### Hardware Profiles

| Profile         | GPU          | LLM               | VLM                 | Deployment        |
| :-------------- | :----------- | :---------------- | :------------------ | :---------------- |
| **Local Dev**   | RTX 4060 8GB | 3B–4B (4‑bit NF4) | 2B–3B quantized     | Docker Compose    |
| **Team Server** | 24GB–48GB    | 7B–14B Instruct   | 7B class            | Kubernetes (Helm) |
| **Production**  | A100/H100    | vLLM distributed  | Multi‑LoRA adapters | K8s + autoscaling |

---

## Project Structure

```
AegisAI_Enterprise_Copilot/
├── README.md                                   # Project documentation
├── pyproject.toml                              # Python project configuration & dependencies
├── package.json                                # Node.js workspace & scripts
├── .env.example                                # Environment variables template
├── ENTERPRISE_LLM_VLM_AI_ENGINEER_BLUEPRINT.md # Technical blueprint & development roadmap
│
├── apps/                                       # Application layer
│   ├── api-python/                             # FastAPI main application
│   │   └── app/
│   │       ├── main.py                         # Application entry point
│   │       ├── routes/                         # API route handlers
│   │       ├── schemas/                        # Pydantic data models
│   │       └── services/                       # Business logic services
│   ├── gateway-node/                           # Node.js integration gateway (webhooks, CRM adapters)
│   │   └── src/
│   │       ├── index.ts
│   │       ├── routes/
│   │       └── clients/
│   └── web-console/                            # Optional frontend (Next.js)
│
├── ai/                                         # AI runtime modules
│   ├── orchestrator/                           # Agent graph, planner, tool router
│   ├── rag/                                    # RAG pipeline
│   │   ├── chunking/                           # Hybrid chunking strategies
│   │   ├── retriever/                          # Vector & hybrid search
│   │   ├── reranker/                           # Result re-ranking
│   │   └── prompting/                          # Grounded answer generation
│   ├── llm/                                    # LLM inference
│   │   ├── serving/                            # HuggingFace pipeline with streaming
│   │   ├── adapters/                           # LoRA/QLoRA adapter loading
│   │   └── tool_calling/                       # Tool registry & parsing
│   ├── vlm/                                    # VLM inference
│   │   ├── preprocess/                         # OCR & layout preprocessing
│   │   ├── inference/                          # VLM serving
│   │   └── evaluators/                         # Doc QA evaluation
│   └── intent/                                 # Intent classification
│       ├── training/                           # Intent classifier fine-tuning
│       └── inference/                          # Intent routing
│
├── pipelines/                                  # Data & model pipelines
│   ├── ingestion/                              # Data extraction & cleaning
│   ├── feature_store/                          # Feature computation & storage
│   ├── indexing/                               # Embedding generation & vector indexing
│   └── scheduled_jobs/                         # Nightly batch jobs (ETL, re-index)
│
├── training/                                   # Model training
│   ├── llm_sft/                                # LLM QLoRA SFT
│   │   ├── configs/                            # Training configs
│   │   ├── scripts/                            # Training scripts
│   │   └── datasets/                           # Instruction datasets
│   ├── vlm_lora/                               # VLM adapter tuning
│   ├── intent_cls/                             # Intent classifier training
│   ├── distillation/                           # Knowledge distillation
│   └── compression/                            # Quantization & benchmarking
│
├── evaluation/                                 # Evaluation suite
│   ├── offline/                                # Offline benchmarks & release gates
│   ├── online/                                 # Online A/B & canary evaluation
│   ├── redteam/                                # Safety & adversarial testing
│   └── benchmarks/                             # Benchmark datasets & reports
│
├── infra/                                      # Infrastructure as Code
│   ├── docker/                                 # Dockerfiles & Compose
│   ├── k8s/                                    # Kubernetes manifests (Helm)
│   ├── terraform/                              # AWS infrastructure provisioning
│   └── monitoring/                             # Prometheus/Grafana configs
│
├── tests/                                      # Test suite
│   ├── unit/                                   # Unit tests
│   ├── integration/                            # Integration tests
│   ├── e2e/                                    # End-to-end tests
│   └── conftest.py                             # Shared fixtures
│
├── data/                                       # Datasets (gitignored)
│   └── samples/                                # Sample data for development
│       ├── account_signal.sample.json          # CRM signal schema
│       ├── knowledge_chunk.sample.json          # Knowledge base schema
│       └── vlm_sample.sample.json              # VLM QA sample schema
│
└── docs/                                       # Documentation
    ├── architecture/                           # System design & data contracts
    ├── api-contracts/                          # OpenAPI spec & Postman collection
    ├── runbooks/                               # Setup, demo, release guides
    └── ADR/                                    # Architecture Decision Records
```

---

## Quick Start

### Prerequisites

- Python ≥ 3.11
- Node.js ≥ 18 (for gateway service)
- CUDA GPU recommended (auto-fallback to CPU)
- RTX 4060 8GB or equivalent for local inference

### 1. Installation

```powershell
# Clone the repository
git clone https://github.com/Enigmask22/AegisAI_Enterprise_Copilot.git
cd AegisAI_Enterprise_Copilot

# Create virtual environment (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Upgrade pip and install core dependencies
python -m pip install --upgrade pip
pip install -e ".[dev]"

# Install AI dependencies (GPU recommended)
pip install -e ".[full]"   # all: llm + rag + training + dev
# or selectively:
pip install -e ".[llm,rag]"   # LLM inference + RAG only
pip install -e ".[training]"  # Training dependencies only

# Install gateway dependencies
npm install
```

### 2. Configure Environment

```powershell
# Copy the example environment file
copy .env.example .env

# Edit .env with your settings:
#   - MODEL_ID: HuggingFace model name (default: Qwen/Qwen2.5-3B-Instruct)
#   - EMBEDDING_MODEL: embedding model (default: sentence-transformers/all-MiniLM-L6-v2)
#   - DEVICE: "cuda" or "cpu"
#   - DATABASE_URL, CHROMA_PERSIST_DIR, etc.
```

### 3. Verify Installation

```powershell
# Run lint check
.\.venv\Scripts\python.exe -m ruff check .

# Run unit tests
.\.venv\Scripts\python.exe -m pytest tests/unit/

# Verify gateway builds
npm --prefix apps/gateway-node run build
```

---

## Running the API

```powershell
# Start the FastAPI server (development mode with hot reload)
uvicorn app.main:app --reload --app-dir apps/api-python

# Start on a specific host/port
uvicorn app.main:app --host 0.0.0.0 --port 8000 --app-dir apps/api-python
```

**Health check:**

```bash
curl http://127.0.0.1:8000/api/v1/health
```

**Response:**

```json
{
  "status": "healthy",
  "version": "0.1.0",
  "timestamp": "2026-04-26T10:00:00+07:00",
  "services": {
    "llm": "ready",
    "vlm": "ready",
    "rag": "ready",
    "intent": "ready"
  }
}
```

---

## API Reference

### Interactive Documentation

Once the server is running, access:

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **OpenAPI JSON:** `http://localhost:8000/openapi.json`

### Available Endpoints

| Method | Endpoint                                 | Description                          | Auth Required |
| :----- | :--------------------------------------- | :----------------------------------- | :------------ |
| `GET`  | `/api/v1/health`                         | Health check & service status        | No            |
| `GET`  | `/api/v1/metrics`                        | Prometheus metrics                   | No            |
| `POST` | `/api/v1/insights/accounts/{account_id}` | Generate CRM insights for an account | Yes           |
| `POST` | `/api/v1/chat/query`                     | Enterprise chatbot with RAG          | Yes           |
| `POST` | `/api/v1/intent/classify`                | Classify user query intent           | Yes           |
| `POST` | `/api/v1/vlm/analyze`                    | Analyze document/image with VLM      | Yes           |

### Authentication Headers

Protected endpoints require:

| Header        | Description              | Example                     |
| :------------ | :----------------------- | :-------------------------- |
| `X-User-Role` | RBAC role                | `admin`, `sales`, `support` |
| `X-Tenant-Id` | Multi-tenant identifier  | `tenant-001`                |
| `X-User-Id`   | (Optional) User identity | `user-42`                   |

### Example: CRM Insight Generation

```bash
curl -X POST "http://localhost:8000/api/v1/insights/accounts/acc-001" \
  -H "Content-Type: application/json" \
  -H "X-User-Role: sales" \
  -H "X-Tenant-Id: tenant-001" \
  -d '{"window_days": 30}'
```

**Response:**

```json
{
  "account_id": "acc-001",
  "summary": "Account shows strong engagement with 2 active opportunities in pipeline. Renewal risk is low.",
  "risk_level": "low",
  "opportunities": [
    "Upsell advanced analytics module",
    "Expand to additional departments"
  ],
  "recommended_actions": [
    "Schedule Q3 roadmap review",
    "Assign dedicated customer success manager"
  ],
  "evidence_refs": [
    "Deal velocity increased 40% in last 30 days",
    "Support tickets down 60% quarter-over-quarter"
  ],
  "generated_at": "2026-04-26T10:00:00+07:00"
}
```

### Example: Chat Query with RAG

```bash
curl -X POST "http://localhost:8000/api/v1/chat/query" \
  -H "Content-Type: application/json" \
  -H "X-User-Role: support" \
  -H "X-Tenant-Id: tenant-001" \
  -d '{
    "query": "What is the SLA for priority 1 support tickets?",
    "context_scope": "internal_support",
    "tool_mode": "auto"
  }'
```

**Response:**

```json
{
  "answer": "According to the SLA policy (document ref: POL-SLA-2025), priority 1 support tickets must be acknowledged within 15 minutes and resolved within 4 hours during business hours.",
  "citations": [
    {
      "source": "POL-SLA-2025",
      "section": "3.2.1 Priority Response Times",
      "relevance": 0.94
    }
  ],
  "tools_used": ["kb_search"],
  "confidence": 0.92,
  "inference_time_ms": 850
}
```

### Example: Intent Classification

```bash
curl -X POST "http://localhost:8000/api/v1/intent/classify" \
  -H "Content-Type: application/json" \
  -H "X-User-Role: support" \
  -H "X-Tenant-Id: tenant-001" \
  -d '{"text": "I need to escalate a critical bug to the engineering team"}'
```

**Response:**

```json
{
  "intent": "support_escalation",
  "score": 0.91,
  "route_target": "action_agent",
  "alternatives": [
    { "intent": "product_question", "score": 0.05 },
    { "intent": "sales_follow_up", "score": 0.02 }
  ]
}
```

### Example: VLM Document Analysis

```bash
curl -X POST "http://localhost:8000/api/v1/vlm/analyze" \
  -H "X-User-Role: legal" \
  -H "X-Tenant-Id: tenant-001" \
  -F "file=@contract_page_1.pdf" \
  -F "question=What is the termination notice period?"
```

**Response:**

```json
{
  "extracted_text": "...",
  "answer": "The termination notice period is 30 calendar days as specified in Section 7.2.",
  "bbox_refs": [{ "section": "7.2", "coordinates": [120, 450, 380, 480] }],
  "confidence": 0.89,
  "inference_time_ms": 1200
}
```

---

## Training & Fine-tuning

### QLoRA Fine-tuning (LLM)

Fine-tune a 3B-4B model for domain-specific instruction following on RTX 4060 8GB:

```powershell
# Run LLM SFT with QLoRA
.\.venv\Scripts\python.exe training/llm_sft/scripts/train.py \
  --config training/llm_sft/configs/qlora_qwen25_3b.yaml
```

**Baseline QLoRA configuration (8GB-friendly):**

| Parameter                   | Value                                                                       |
| :-------------------------- | :-------------------------------------------------------------------------- |
| `load_in_4bit`              | `true`                                                                      |
| `bnb_4bit_quant_type`       | `nf4`                                                                       |
| `bnb_4bit_use_double_quant` | `true`                                                                      |
| `lora_r`                    | `16`                                                                        |
| `lora_alpha`                | `32`                                                                        |
| `lora_dropout`              | `0.05`                                                                      |
| `target_modules`            | `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj` |
| `max_seq_length`            | `1024` (increase to 2048 if memory permits)                                 |
| `micro_batch_size`          | `1`                                                                         |
| `gradient_accumulation`     | `16–32`                                                                     |
| `learning_rate`             | `2e-4`                                                                      |
| `optimizer`                 | `AdamW 8-bit`                                                               |

### Intent Classifier Fine-tuning

Train a lightweight classifier (DistilBERT/MiniLM-class) for intent routing:

```powershell
.\.venv\Scripts\python.exe training/intent_cls/scripts/train.py \
  --config training/intent_cls/configs/classifier.yaml
```

**Target:** Macro F1 ≥ 0.85 on 5+ intent classes.

### Model Compression & Benchmarking

Evaluate quantized model variants for quality-latency-memory tradeoffs:

```powershell
.\.venv\Scripts\python.exe training/compression/benchmark_quant.py
```

**Benchmark matrix tracked:**

| Metric          | Description                     |
| :-------------- | :------------------------------ |
| VRAM Peak       | Max GPU memory during inference |
| p50/p95 Latency | Response time percentiles       |
| Tokens/sec      | Generation throughput           |
| Task Quality    | Accuracy/F1 on eval set         |

---

## Evaluation

### Offline Evaluation

Run the full offline eval suite across all modules:

```powershell
.\.venv\Scripts\python.exe evaluation/offline/run_offline_eval.py
```

### Release Gate

Check if the current model passes quality gates for deployment:

```powershell
.\.venv\Scripts\python.exe evaluation/offline/check_release_gate.py
```

### Evaluation Metrics

**LLM & RAG:**

| Metric               | Description                           | MVP Threshold |
| :------------------- | :------------------------------------ | :------------ |
| Recall@k             | Retrieval recall                      | ≥ 0.80        |
| MRR                  | Mean Reciprocal Rank                  | ≥ 0.70        |
| nDCG                 | Normalized Discounted Cumulative Gain | ≥ 0.75        |
| Groundedness Score   | Answer supported by retrieved context | ≥ 0.80        |
| Hallucination Rate   | Unsupported claim rate                | ≤ 0.10        |
| Tool-calling Success | Correct tool invocation               | ≥ 0.85        |

**Intent Classification:**

| Metric         | MVP Threshold |
| :------------- | :------------ |
| Macro F1       | ≥ 0.85        |
| Route Accuracy | ≥ 0.90        |

**VLM:**

| Metric             | MVP Threshold |
| :----------------- | :------------ |
| OCR Token Accuracy | ≥ 0.85        |
| Doc QA F1          | ≥ 0.70        |

**System:**

| Metric                   | MVP Threshold |
| :----------------------- | :------------ |
| Chat p95 Latency (local) | < 3.0s        |
| API Error Rate           | < 1%          |
| GPU Utilization          | ≥ 60%         |

---

## Deployment

### Option A: Docker Compose (Local Dev)

```powershell
# Build and start all services
docker compose -f infra/docker/docker-compose.yml up --build -d

# Check service status
docker compose ps

# View logs
docker compose logs -f api-python

# Stop all services
docker compose -f infra/docker/docker-compose.yml down
```

**Services:**

| Service        | Port   | Description             |
| :------------- | :----- | :---------------------- |
| `api-python`   | `8000` | FastAPI REST API        |
| `gateway-node` | `3000` | Node.js webhook gateway |
| `chromadb`     | `8001` | Vector database         |
| `prometheus`   | `9090` | Metrics collection      |
| `grafana`      | `3001` | Monitoring dashboards   |

### Option B: Kubernetes (Team Server / Production)

```powershell
# Deploy with Helm
helm upgrade --install aegisai infra/k8s/helm/aegisai \
  --namespace aegisai \
  --create-namespace \
  --values infra/k8s/helm/aegisai/values.yaml

# Check deployment status
kubectl get pods -n aegisai

# Port-forward for local access
kubectl port-forward -n aegisai svc/aegisai-api 8000:8000
```

### Option C: Infrastructure Provisioning (Terraform)

```powershell
cd infra/terraform

# Initialize Terraform
terraform init

# Plan infrastructure changes
terraform plan -var="environment=staging"

# Apply (provision AWS EKS cluster, networking, IAM)
terraform apply -var="environment=staging"
```

---

## Observability & Monitoring

### Prometheus Metrics

All services expose Prometheus metrics at `/api/v1/metrics`. Key metrics tracked:

| Metric                             | Description                          |
| :--------------------------------- | :----------------------------------- |
| `request_latency_seconds`          | API endpoint latency (p50/p95/p99)   |
| `request_total`                    | Request count by endpoint and status |
| `llm_token_count`                  | Tokens generated per request         |
| `rag_retrieval_hits`               | Retrieval hit/miss ratio             |
| `vlm_inference_duration_seconds`   | VLM processing time                  |
| `intent_classification_confidence` | Intent confidence distribution       |
| `gpu_memory_used_bytes`            | GPU memory utilization               |
| `gpu_utilization_percent`          | GPU compute utilization              |

### Grafana Dashboards

Pre-configured dashboards in `infra/monitoring/dashboards/`:

- **AI Service Overview:** Latency, throughput, error rates across all services
- **LLM Performance:** Token throughput, generation latency, memory usage
- **RAG Quality:** Retrieval recall, groundedness, hallucination rate
- **GPU Utilization:** Memory, compute, temperature trends

### Alerting Rules

Defined in `infra/monitoring/rules/`:

| Alert                | Condition                      | Severity |
| :------------------- | :----------------------------- | :------- |
| High API Latency     | p95 > 5s for 5 min             | Warning  |
| GPU Memory Exhausted | VRAM > 95% for 10 min          | Critical |
| RAG Quality Drop     | Groundedness < 0.70 for 30 min | Warning  |
| High Error Rate      | Error rate > 5% for 5 min      | Critical |

---

## Nightly Jobs

Scheduled batch jobs for data freshness and model maintenance:

```powershell
# Run full nightly pipeline (ETL + re-index + eval)
.\.venv\Scripts\python.exe pipelines/scheduled_jobs/nightly.py
```

**What nightly does:**

1. Ingests new CRM data and documents
2. Updates feature store for account signals
3. Re-indexes changed documents in ChromaDB
4. Runs offline evaluation on latest data
5. Generates daily quality report

---

## Validation Checklist

Run this before submitting a PR or deploying:

```powershell
# Code quality
.\.venv\Scripts\python.exe -m ruff check .

# Unit & integration tests
.\.venv\Scripts\python.exe -m pytest

# Gateway build check
npm --prefix apps/gateway-node install
npm --prefix apps/gateway-node run build

# Nightly pipeline (data freshness)
.\.venv\Scripts\python.exe pipelines/scheduled_jobs/nightly.py

# Offline evaluation
.\.venv\Scripts\python.exe evaluation/offline/run_offline_eval.py

# Compression benchmark
.\.venv\Scripts\python.exe training/compression/benchmark_quant.py

# Release gate (must pass)
.\.venv\Scripts\python.exe evaluation/offline/check_release_gate.py
```

---

## Documentation

| Document                                             | Description                               |
| :--------------------------------------------------- | :---------------------------------------- |
| `docs/architecture/system_overview.md`               | Complete system architecture              |
| `docs/architecture/data_contracts.md`                | Data schemas & contracts                  |
| `docs/architecture/threat_model.md`                  | Security threat model                     |
| `docs/api-contracts/openapi.yaml`                    | Full OpenAPI specification                |
| `docs/api-contracts/openapi-summary.md`              | API summary                               |
| `docs/api-contracts/AegisAI.postman_collection.json` | Postman collection for manual testing     |
| `docs/runbooks/local_setup.md`                       | Detailed local setup guide                |
| `docs/runbooks/security_checklist.md`                | Security hardening checklist              |
| `docs/runbooks/demo_script.md`                       | End-to-end demo walkthrough               |
| `docs/runbooks/release_notes_v0.1.0.md`              | Release notes                             |
| `docs/ADR/`                                          | Architecture Decision Records             |
| `ENTERPRISE_LLM_VLM_AI_ENGINEER_BLUEPRINT.md`        | Technical blueprint & development roadmap |

---

## Tech Stack

| Category                | Technologies                                                                      |
| :---------------------- | :-------------------------------------------------------------------------------- |
| **LLM Inference**       | HuggingFace Transformers, BitsAndBytes (4-bit NF4), PEFT (LoRA/QLoRA), Accelerate |
| **VLM**                 | Transformers, OCR preprocessing, document layout parsing                          |
| **RAG & Embeddings**    | ChromaDB, Sentence-Transformers, hybrid search, reranking                         |
| **Agent Orchestration** | Custom agent graph, tool registry, guardrails                                     |
| **API Serving**         | FastAPI, Uvicorn, Pydantic, httpx                                                 |
| **Gateway**             | Node.js, Express, TypeScript                                                      |
| **Training**            | TRL (SFTTrainer), Datasets, QLoRA, AdamW 8-bit                                    |
| **Compression**         | BitsAndBytes quantization, ONNX export, TensorRT                                  |
| **Data**                | Pandas, NumPy, PyYAML, python-dotenv                                              |
| **MLOps**               | MLflow (experiment tracking), DVC (dataset versioning), Airflow (orchestration)   |
| **CI/CD**               | GitHub Actions, Ruff (linting), pytest                                            |
| **Containerization**    | Docker, Docker Compose, Kubernetes (Helm)                                         |
| **Infrastructure**      | Terraform, AWS (EKS, EC2, S3, RDS)                                                |
| **Observability**       | Prometheus, Grafana, structlog, OpenTelemetry                                     |

---

## License

This project is licensed under the MIT License.

---

<p align="center">
  <sub>Built for AI Engineer Fresher/Junior portfolio — ready for production evaluation by hiring managers.</sub>
</p>
