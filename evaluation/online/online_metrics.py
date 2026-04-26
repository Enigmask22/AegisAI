from dataclasses import dataclass


@dataclass
class OnlineMetrics:
    request_count: int = 0
    total_latency_ms: float = 0.0
    error_count: int = 0

    def add_request(self, latency_ms: float, is_error: bool) -> None:
        self.request_count += 1
        self.total_latency_ms += latency_ms
        if is_error:
            self.error_count += 1

    @property
    def avg_latency_ms(self) -> float:
        if self.request_count == 0:
            return 0.0
        return self.total_latency_ms / self.request_count

    @property
    def error_rate(self) -> float:
        if self.request_count == 0:
            return 0.0
        return self.error_count / self.request_count
