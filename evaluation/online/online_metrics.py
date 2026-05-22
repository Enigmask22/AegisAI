from dataclasses import dataclass, field


@dataclass
class OnlineMetrics:
    request_count: int = 0
    total_latency_ms: float = 0.0
    error_count: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    latency_samples: list[float] = field(default_factory=list)
    _max_samples: int = 1000

    def add_request(
        self,
        latency_ms: float,
        is_error: bool,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        cost: float = 0.0,
    ) -> None:
        self.request_count += 1
        self.total_latency_ms += latency_ms
        self.total_tokens += prompt_tokens + completion_tokens
        self.total_cost += cost
        if is_error:
            self.error_count += 1
        self.latency_samples.append(latency_ms)
        if len(self.latency_samples) > self._max_samples:
            self.latency_samples = self.latency_samples[-self._max_samples:]

    @property
    def avg_latency_ms(self) -> float:
        if self.request_count == 0:
            return 0.0
        return self.total_latency_ms / self.request_count

    def percentile_latency(self, pct: float) -> float:
        if not self.latency_samples:
            return 0.0
        sorted_samples = sorted(self.latency_samples)
        idx = int(pct / 100.0 * len(sorted_samples))
        idx = min(idx, len(sorted_samples) - 1)
        return sorted_samples[idx]

    @property
    def p50_latency_ms(self) -> float:
        return self.percentile_latency(50.0)

    @property
    def p95_latency_ms(self) -> float:
        return self.percentile_latency(95.0)

    @property
    def error_rate(self) -> float:
        if self.request_count == 0:
            return 0.0
        return self.error_count / self.request_count

    @property
    def avg_tokens_per_request(self) -> float:
        if self.request_count == 0:
            return 0.0
        return self.total_tokens / self.request_count
