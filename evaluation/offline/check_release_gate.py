import json
from pathlib import Path

OFFLINE_METRICS_FILE = Path("artifacts/eval/offline_metrics.json")
QUANT_BENCHMARK_FILE = Path("artifacts/benchmarks/quantization_matrix.json")

THRESHOLDS = {
    "intent_macro_f1_proxy": 0.85,
    "rag_grounded_rate": 0.80,
    "vlm_doc_qa_f1_proxy": 0.70,
    "chat_p95_latency_ms": 3000,
}


def _load_json(path: Path) -> dict | list:
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy artifact: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def run_release_gate() -> None:
    offline_metrics = _load_json(OFFLINE_METRICS_FILE)
    quant_matrix = _load_json(QUANT_BENCHMARK_FILE)

    if not isinstance(offline_metrics, dict):
        raise TypeError("offline metrics phải là object JSON")
    if not isinstance(quant_matrix, list) or not quant_matrix:
        raise TypeError("quantization matrix phải là mảng không rỗng")

    failures: list[str] = []

    intent_f1 = float(offline_metrics.get("intent_macro_f1_proxy", 0.0))
    rag_grounded = float(offline_metrics.get("rag_grounded_rate", 0.0))
    vlm_f1 = float(offline_metrics.get("vlm_doc_qa_f1_proxy", 0.0))

    if intent_f1 < THRESHOLDS["intent_macro_f1_proxy"]:
        failures.append(
            f"Intent macro F1 {intent_f1:.3f} < {THRESHOLDS['intent_macro_f1_proxy']:.2f}"
        )
    if rag_grounded < THRESHOLDS["rag_grounded_rate"]:
        failures.append(
            f"RAG grounded rate {rag_grounded:.3f} < {THRESHOLDS['rag_grounded_rate']:.2f}"
        )
    if vlm_f1 < THRESHOLDS["vlm_doc_qa_f1_proxy"]:
        failures.append(
            f"VLM doc QA F1 {vlm_f1:.3f} < {THRESHOLDS['vlm_doc_qa_f1_proxy']:.2f}"
        )

    best_latency = min(float(row.get("p95_latency_ms", 10_000)) for row in quant_matrix)
    if best_latency >= THRESHOLDS["chat_p95_latency_ms"]:
        failures.append(
            f"Best chat p95 latency {best_latency:.1f}ms >= {THRESHOLDS['chat_p95_latency_ms']}ms"
        )

    if failures:
        print("Release gate FAILED:")
        for failure in failures:
            print(f"- {failure}")
        raise SystemExit(1)

    print("Release gate PASSED")
    summary_line = (
        f"| intent_f1={intent_f1:.3f} | "
        f"rag_grounded={rag_grounded:.3f} | "
        f"vlm_f1={vlm_f1:.3f} | "
        f"best_p95={int(best_latency)}ms |"
    )
    print(summary_line)


if __name__ == "__main__":
    run_release_gate()
