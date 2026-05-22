"""LLM Service Wrapper – Cầu nối giữa ChatService và LLMInferenceEngine.

Module này quản lý vòng đời của model LLM:
- Startup: Load model quantized vào bộ nhớ.
- Shutdown: Giải phóng model khi app dừng.
- Inference: Nhận prompt, trả về response.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ai.llm.serving.inference import LLMInferenceConfig, LLMInferenceEngine

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Config mặc định cho production
# ---------------------------------------------------------------------------
_DEFAULT_LLM_CONFIG_KWARGS: dict[str, object] = {
    "model_id": "Qwen/Qwen2.5-3B-Instruct",
    "load_in_4bit": True,
    "bnb_4bit_quant_type": "nf4",
    "bnb_4bit_use_double_quant": True,
    "bnb_4bit_compute_dtype": "bfloat16",
    "device_map": "auto",
    "max_new_tokens": 256,
    "temperature": 0.1,
    "do_sample": False,
}


def _get_default_config() -> LLMInferenceConfig:
    """Trả về LLMInferenceConfig mặc định (lazy import để tránh dependency torch khi test)."""
    from ai.llm.serving.inference import LLMInferenceConfig as _Config

    return _Config(**_DEFAULT_LLM_CONFIG_KWARGS)  # type: ignore[arg-type]


class LLMService:
    """Service wrapper quản lý LLM inference trong ứng dụng FastAPI."""

    def __init__(self, config: LLMInferenceConfig | None = None) -> None:
        """
        Khởi tạo LLMService.

        Input:
            config: LLMInferenceConfig | None - Cấu hình model. None => dùng DEFAULT_LLM_CONFIG.
        """
        self._config = config or _get_default_config()
        self._engine: LLMInferenceEngine | None = None  # type: ignore[name-defined]
        self._loaded: bool = False

    @property
    def is_ready(self) -> bool:
        """Kiểm tra service đã sẵn sàng chưa."""
        return self._loaded and self._engine is not None and self._engine.is_loaded

    def startup(self) -> None:
        """
        Load model vào bộ nhớ khi ứng dụng khởi động.
        Gọi từ FastAPI lifespan event.
        """
        from ai.llm.serving.inference import LLMInferenceEngine as _Engine

        logger.info("🚀 Đang khởi động LLMService với model %s...", self._config.model_id)
        try:
            self._engine = _Engine(self._config)
            self._engine.load()
            self._loaded = True
            logger.info("✅ LLMService đã sẵn sàng.")
        except Exception as exc:
            logger.error("❌ Không thể khởi động LLMService: %s", exc)
            raise

    def shutdown(self) -> None:
        """
        Giải phóng model khỏi bộ nhớ khi ứng dụng tắt.
        Gọi từ FastAPI lifespan event.
        """
        logger.info("🔽 Đang tắt LLMService...")
        if self._engine:
            self._engine.unload()
        self._loaded = False
        logger.info("✅ LLMService đã tắt.")

    def generate(
        self,
        prompt: str,
        max_new_tokens: int | None = None,
        temperature: float | None = None,
        system_prompt: str | None = None,
    ) -> str:
        """
        Sinh văn bản từ prompt sử dụng LLM.

        Input:
            prompt: str - Prompt đầu vào (đã được format với system prompt bởi caller).
            max_new_tokens: int | None - Số token tối đa.
            temperature: float | None - Nhiệt độ sampling.
            system_prompt: str | None - System prompt ghi đè.

        Output:
            str - Văn bản sinh ra từ LLM.

        Raises:
            RuntimeError: Nếu model không thể load được.
        """
        if not self.is_ready:
            logger.info("LLM not loaded, starting up...")
            self.startup()
        if not self.is_ready:
            raise RuntimeError("LLMService could not load the model.")
        return self._engine.generate(  # type: ignore[union-attr]
            prompt=prompt,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            system_prompt=system_prompt,
        )

    def generate_stream(
        self,
        prompt: str,
        max_new_tokens: int | None = None,
        temperature: float | None = None,
        system_prompt: str | None = None,
    ) -> Iterator[str]:
        """Stream generated tokens one at a time."""
        if not self.is_ready:
            logger.info("LLM not loaded, starting up...")
            self.startup()
        if not self.is_ready:
            raise RuntimeError("LLMService could not load the model.")
        yield from self._engine.generate_stream(  # type: ignore[union-attr]
            prompt=prompt,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            system_prompt=system_prompt,
        )


# ---------------------------------------------------------------------------
# Singleton management
# ---------------------------------------------------------------------------
_llm_service: LLMService | None = None


def get_llm_service() -> LLMService:
    """Lấy singleton LLMService."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service