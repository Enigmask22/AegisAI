# Local Setup Runbook (RTX 4060 8GB-first)

## 1. Python `.venv`

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

## 2. Chạy API

```powershell
uvicorn app.main:app --reload --app-dir apps/api-python
```

Gọi API protected cần headers:

- X-User-Role
- X-Tenant-Id
- X-User-Id (optional)

## 3. Chạy gateway Node

```powershell
npm --prefix apps/gateway-node install
npm --prefix apps/gateway-node run dev
```

Metrics endpoint:

- Python API: `GET /api/v1/metrics`
- Gateway: `GET /metrics`

## 4. Chạy pipelines mẫu

```powershell
python pipelines/scheduled_jobs/nightly.py
python evaluation/offline/run_offline_eval.py
python training/compression/benchmark_quant.py
python evaluation/offline/check_release_gate.py
```

## 5. Chạy test

```powershell
pytest
```
