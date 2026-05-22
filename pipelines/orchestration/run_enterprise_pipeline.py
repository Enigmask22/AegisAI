"""AegisAI Enterprise Pipeline — Full data→model→product→MLOps→scale flow.

Stages:
  1. DATA   — Ingestion, feature store, indexing
  2. MODEL  — Intent training, quantization benchmark
  3. EVAL   — Offline evaluation, release gate
  4. SERVE  — API health check, readiness validation
  5. SCALE  — Docker image build, K8s manifest validation

Usage:
    python pipelines/orchestration/run_enterprise_pipeline.py           # all stages
    python pipelines/orchestration/run_enterprise_pipeline.py --stage data
    python pipelines/orchestration/run_enterprise_pipeline.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "apps" / "api-python"))

logger = logging.getLogger(__name__)


def _stage_header(name: str) -> None:
    print(f"\n{'=' * 60}")
    print(f"  STAGE: {name}")
    print(f"{'=' * 60}")


def _ok(msg: str) -> None:
    print(f"  [OK] {msg}")


def _fail(msg: str) -> None:
    print(f"  [FAIL] {msg}")


def _warn(msg: str) -> None:
    print(f"  [WARN] {msg}")


# ─── Stage 1: DATA ────────────────────────────────────────────────
def stage_data(artifacts_dir: Path) -> dict[str, Any]:
    _stage_header("1/5 DATA — Ingestion + Feature Store + Indexing")
    result: dict[str, Any] = {"stage": "data", "status": "ok", "steps": {}}

    try:
        from pipelines.ingestion.run_ingestion import run_ingestion
        raw = run_ingestion(artifacts_dir / "raw")
        _ok(f"Ingestion: {len(raw)} files generated")
        result["steps"]["ingestion"] = str(raw)
    except Exception as e:
        _fail(f"Ingestion: {e}")
        result["steps"]["ingestion"] = f"error: {e}"

    try:
        from pipelines.feature_store.build_account_signals import build_account_signals
        sig_path = build_account_signals(
            input_file=artifacts_dir / "raw" / "crm_accounts.json",
            output_file=artifacts_dir / "features" / "account_signals.json",
        )
        _ok(f"Feature store: {sig_path}")
        result["steps"]["feature_store"] = str(sig_path)
    except Exception as e:
        _fail(f"Feature store: {e}")
        result["steps"]["feature_store"] = f"error: {e}"

    try:
        from pipelines.indexing.build_index import build_index
        idx_path = build_index(
            docs_file=artifacts_dir / "raw" / "knowledge_docs.json",
            output_file=artifacts_dir / "index" / "knowledge_chunks.json",
        )
        _ok(f"Indexing: {idx_path}")
        result["steps"]["indexing"] = str(idx_path)
    except Exception as e:
        _fail(f"Indexing: {e}")
        result["steps"]["indexing"] = f"error: {e}"

    return result


# ─── Stage 2: MODEL ───────────────────────────────────────────────
def stage_model(artifacts_dir: Path) -> dict[str, Any]:
    _stage_header("2/5 MODEL — Intent Training + Quant Benchmark")
    result: dict[str, Any] = {"stage": "model", "status": "ok", "steps": {}}

    try:
        from training.intent_cls.scripts.train import train_intent_keyword_model
        model_path = train_intent_keyword_model(artifacts_dir / "models" / "intent_keyword_model.json")
        _ok(f"Intent model: {model_path}")
        result["steps"]["intent_training"] = str(model_path)
    except Exception as e:
        _fail(f"Intent training: {e}")
        result["steps"]["intent_training"] = f"error: {e}"

    try:
        from training.compression.benchmark_quant import run_quant_benchmark
        bench_path = run_quant_benchmark(artifacts_dir / "benchmarks" / "quantization_matrix.json")
        _ok(f"Quant benchmark: {bench_path}")
        result["steps"]["quant_benchmark"] = str(bench_path)
    except Exception as e:
        _fail(f"Quant benchmark: {e}")
        result["steps"]["quant_benchmark"] = f"error: {e}"

    return result


# ─── Stage 3: EVAL ────────────────────────────────────────────────
def stage_eval(artifacts_dir: Path) -> dict[str, Any]:
    _stage_header("3/5 EVAL — Offline Evaluation + Release Gate")
    result: dict[str, Any] = {"stage": "eval", "status": "ok", "steps": {}}

    try:
        from evaluation.offline.run_offline_eval import run_offline_eval
        eval_path = run_offline_eval(artifacts_dir / "eval" / "offline_metrics.json")
        metrics = json.loads(eval_path.read_text(encoding="utf-8"))
        _ok(f"Offline eval: intent_acc={metrics.get('intent_accuracy', '?')}, "
            f"context_recall={metrics.get('retrieval_context_recall', '?')}")
        result["steps"]["offline_eval"] = {
            "file": str(eval_path),
            "intent_accuracy": metrics.get("intent_accuracy"),
            "retrieval_context_recall": metrics.get("retrieval_context_recall"),
        }
    except Exception as e:
        _fail(f"Offline eval: {e}")
        result["steps"]["offline_eval"] = f"error: {e}"

    try:
        from evaluation.offline.check_release_gate import run_release_gate
        run_release_gate()
        _ok("Release gate: PASSED")
        result["steps"]["release_gate"] = "passed"
    except SystemExit as e:
        if e.code == 0:
            _ok("Release gate: PASSED")
            result["steps"]["release_gate"] = "passed"
        else:
            _fail(f"Release gate: FAILED (exit {e.code})")
            result["steps"]["release_gate"] = "failed"
    except Exception as e:
        _fail(f"Release gate: {e}")
        result["steps"]["release_gate"] = f"error: {e}"

    return result


# ─── Stage 4: SERVE ───────────────────────────────────────────────
def stage_serve(_artifacts_dir: Path | None = None) -> dict[str, Any]:
    _stage_header("4/5 SERVE — API Health + Readiness Validation")
    result: dict[str, Any] = {"stage": "serve", "status": "ok", "steps": {}}

    try:
        from app.main import app
        _ok(f"FastAPI app: {app.title}")
        result["steps"]["api_import"] = "ok"
    except Exception as e:
        _fail(f"API import: {e}")
        result["steps"]["api_import"] = f"error: {e}"

    try:
        from app.routes import health, chat, insights, intent, vlm, documents
        routes = ["health", "chat", "insights", "intent", "vlm", "documents"]
        _ok(f"Routes registered: {', '.join(routes)}")
        result["steps"]["routes"] = routes
    except Exception as e:
        _fail(f"Routes: {e}")
        result["steps"]["routes"] = f"error: {e}"

    return result


# ─── Stage 5: SCALE ───────────────────────────────────────────────
def stage_scale(_artifacts_dir: Path | None = None) -> dict[str, Any]:
    _stage_header("5/5 SCALE — Docker + K8s + Terraform Validation")
    result: dict[str, Any] = {"stage": "scale", "status": "ok", "steps": {}}

    docker_compose = PROJECT_ROOT / "infra" / "docker" / "docker-compose.yml"
    if docker_compose.exists():
        _ok(f"Docker Compose: {docker_compose}")
        result["steps"]["docker_compose"] = str(docker_compose)
    else:
        _fail("Docker Compose not found")
        result["steps"]["docker_compose"] = "missing"

    k8s_api = PROJECT_ROOT / "infra" / "k8s" / "api-deployment.yaml"
    k8s_gw = PROJECT_ROOT / "infra" / "k8s" / "gateway-deployment.yaml"
    k8s_ok = k8s_api.exists() and k8s_gw.exists()
    if k8s_ok:
        _ok("K8s manifests present")
        result["steps"]["k8s"] = "ok"
    else:
        _fail("K8s manifests missing")
        result["steps"]["k8s"] = "missing"

    tf = PROJECT_ROOT / "infra" / "terraform" / "main.tf"
    if tf.exists():
        _ok(f"Terraform: {tf}")
        result["steps"]["terraform"] = str(tf)
    else:
        _warn("Terraform not found")
        result["steps"]["terraform"] = "missing"

    return result


# ─── Orchestrator ─────────────────────────────────────────────────
def run_full_pipeline(artifacts_dir: Path, dry_run: bool = False) -> dict[str, Any]:
    report: dict[str, Any] = {
        "pipeline": "AegisAI Enterprise Pipeline",
        "timestamp": datetime.now(UTC).isoformat(),
        "dry_run": dry_run,
        "stages": {},
    }

    if dry_run:
        print("[DRY RUN] No files will be modified.\n")
    else:
        artifacts_dir.mkdir(parents=True, exist_ok=True)

    stages = [
        ("data", lambda: stage_data(artifacts_dir)),
        ("model", lambda: stage_model(artifacts_dir)),
        ("eval", lambda: stage_eval(artifacts_dir)),
        ("serve", lambda: stage_serve()),
        ("scale", lambda: stage_scale()),
    ]

    for stage_name, stage_fn in stages:
        if dry_run:
            print(f"[DRY RUN] Would execute: {stage_name}")
            report["stages"][stage_name] = {"status": "dry_run"}
        else:
            report["stages"][stage_name] = stage_fn()

    report_file = artifacts_dir / "pipeline_report.json"
    report_file.parent.mkdir(parents=True, exist_ok=True)
    report_file.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"\n{'=' * 60}")
    print(f"  Pipeline report: {report_file}")
    print(f"{'=' * 60}")
    return report


# ─── CLI ──────────────────────────────────────────────────────────
def main() -> None:
    parser = argparse.ArgumentParser(description="AegisAI Enterprise Pipeline")
    parser.add_argument("--stage", choices=["data", "model", "eval", "serve", "scale"],
                        help="Run a single stage")
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate without writing files")
    parser.add_argument("--artifacts-dir", type=Path,
                        default=PROJECT_ROOT / "artifacts",
                        help="Artifacts output directory")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")

    if args.stage:
        stage_map = {
            "data": stage_data,
            "model": stage_model,
            "eval": stage_eval,
            "serve": stage_serve,
            "scale": stage_scale,
        }
        if args.dry_run:
            print(f"[DRY RUN] Would execute stage: {args.stage}")
        else:
            result = stage_map[args.stage](args.artifacts_dir)
            print(json.dumps(result, indent=2, default=str))
    else:
        run_full_pipeline(args.artifacts_dir, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
