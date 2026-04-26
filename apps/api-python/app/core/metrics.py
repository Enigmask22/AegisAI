from collections import deque
from threading import Lock
from typing import cast

from prometheus_client import CONTENT_TYPE_LATEST, REGISTRY, Counter, Gauge, Histogram, generate_latest


def _get_or_create_counter(name: str, description: str, labelnames: tuple[str, ...]) -> Counter:
    collector = REGISTRY._names_to_collectors.get(name)
    if collector is not None:
        return cast(Counter, collector)
    return Counter(name, description, labelnames=labelnames)


def _get_or_create_histogram(name: str, description: str, labelnames: tuple[str, ...]) -> Histogram:
    collector = REGISTRY._names_to_collectors.get(name)
    if collector is not None:
        return cast(Histogram, collector)
    return Histogram(name, description, labelnames=labelnames)


def _get_or_create_gauge(name: str, description: str) -> Gauge:
    collector = REGISTRY._names_to_collectors.get(name)
    if collector is not None:
        return cast(Gauge, collector)
    return Gauge(name, description)


HTTP_REQUESTS_TOTAL = _get_or_create_counter(
    "http_requests_total",
    "Tong so request HTTP theo method/path/status",
    ("job", "method", "path", "status"),
)

HTTP_REQUEST_DURATION_SECONDS = _get_or_create_histogram(
    "http_request_duration_seconds",
    "Phan bo latency HTTP theo method/path",
    ("job", "method", "path"),
)

RAG_GROUNDED_RATE = _get_or_create_gauge(
    "aegis_rag_grounded_rate",
    "Ti le grounded answer trung binh truot cua chat responses",
)

INTENT_ROUTE_ACCURACY = _get_or_create_gauge(
    "aegis_intent_route_accuracy",
    "Ti le route intent dat nguong tin cay trung binh truot",
)

_RAG_WINDOW: deque[float] = deque(maxlen=200)
_INTENT_WINDOW: deque[float] = deque(maxlen=200)
_RAG_LOCK = Lock()
_INTENT_LOCK = Lock()

METRICS_CONTENT_TYPE = CONTENT_TYPE_LATEST


def record_http_request(method: str, path: str, status_code: int, duration_seconds: float) -> None:
    status_text = str(status_code)
    HTTP_REQUESTS_TOTAL.labels(
        job="aegis-api",
        method=method,
        path=path,
        status=status_text,
    ).inc()
    HTTP_REQUEST_DURATION_SECONDS.labels(
        job="aegis-api",
        method=method,
        path=path,
    ).observe(max(0.0, duration_seconds))


def record_rag_grounded(has_citations: bool) -> None:
    sample = 1.0 if has_citations else 0.0
    with _RAG_LOCK:
        _RAG_WINDOW.append(sample)
        average = sum(_RAG_WINDOW) / len(_RAG_WINDOW)
    RAG_GROUNDED_RATE.set(average)


def record_intent_route_accuracy(is_success: bool) -> None:
    sample = 1.0 if is_success else 0.0
    with _INTENT_LOCK:
        _INTENT_WINDOW.append(sample)
        average = sum(_INTENT_WINDOW) / len(_INTENT_WINDOW)
    INTENT_ROUTE_ACCURACY.set(average)


def render_metrics() -> bytes:
    return generate_latest(REGISTRY)
