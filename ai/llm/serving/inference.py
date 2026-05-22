"""LLM Inference Service dùng Hugging Face Transformers + 4-bit Quantization.

Kiến trúc:
- Tự động chọn model phù hợp với RAM/VRAM có sẵn.
- Hỗ trợ Qwen2.5-3B-Instruct (mặc định) hoặc Llama-3.2-3B-Instruct.
- Sử dụng BitsAndBytes 4-bit NF4 để tối ưu bộ nhớ.
- Input: (prompt: str, max_new_tokens: int) -> Output: str
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from collections.abc import Iterator

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TextIteratorStreamer,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Cấu hình mặc định
# ---------------------------------------------------------------------------
DEFAULT_MODEL_ID: str = "Qwen/Qwen2.5-3B-Instruct"
FALLBACK_MODEL_ID: str = "microsoft/Phi-3.5-mini-instruct"

# Prompt template cho instruction-following
QWEN_CHAT_TEMPLATE: str = """<|im_start|>system
Bạn là trợ lý AI doanh nghiệp AegisAI. Chỉ trả lời dựa trên thông tin được cung cấp.
Nếu không đủ bằng chứng, hãy nói rõ.
<|im_end|>
<|im_start|>user
{prompt}
<|im_end|>
<|im_start|>assistant
"""

PHI_CHAT_TEMPLATE: str = """<|system|>
Bạn là trợ lý AI doanh nghiệp AegisAI. Chỉ trả lời dựa trên thông tin được cung cấp.
<|end|>
<|user|>
{prompt}
<|end|>
<|assistant|>
"""


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
@dataclass
class LLMInferenceConfig:
    """Cấu hình cho LLM Inference Service."""

    model_id: str = DEFAULT_MODEL_ID
    load_in_4bit: bool = True
    bnb_4bit_quant_type: str = "nf4"
    bnb_4bit_use_double_quant: bool = True
    bnb_4bit_compute_dtype: str = "bfloat16"
    device_map: str = "auto"
    max_new_tokens: int = 128
    temperature: float = 0.1
    do_sample: bool = False
    chat_template: str = "auto"


# ---------------------------------------------------------------------------
# Inference Engine
# ---------------------------------------------------------------------------
class LLMInferenceEngine:
    """Engine inference LLM với 4-bit quantization hỗ trợ GPU 8GB."""

    def __init__(self, config: LLMInferenceConfig | None = None) -> None:
        """
        Khởi tạo engine với model quantized.

        Input:
            config: LLMInferenceConfig | None - Cấu hình model. Nếu None, dùng mặc định.

        Raises:
            RuntimeError: Nếu không thể load model.
        """
        self._config = config or LLMInferenceConfig()
        self._model: AutoModelForCausalLM | None = None
        self._tokenizer: AutoTokenizer | None = None

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def is_loaded(self) -> bool:
        """Kiểm tra model đã được load chưa."""
        return self._model is not None and self._tokenizer is not None

    @property
    def model_id(self) -> str:
        """Trả về model_id hiện tại."""
        return self._config.model_id

    # ------------------------------------------------------------------
    # Load model
    # ------------------------------------------------------------------
    def load(self, model_id: str | None = None) -> None:
        """
        Load model quantized vào bộ nhớ.

        Input:
            model_id: str | None - ID model từ HuggingFace Hub. Nếu None, dùng config.

        Flow:
            1. Xác định model_id.
            2. Cấu hình BitsAndBytes 4-bit NF4 + double quant.
            3. Load tokenizer + model.
            4. Set pad_token nếu cần.
        """
        if model_id:
            self._config.model_id = model_id

        model_id = self._config.model_id
        logger.info("Đang load model: %s", model_id)

        # Cấu hình quantization
        compute_dtype = torch.bfloat16 if self._config.bnb_4bit_compute_dtype == "bfloat16" else torch.float16
        bnb_config = (
            BitsAndBytesConfig(
                load_in_4bit=self._config.load_in_4bit,
                bnb_4bit_quant_type=self._config.bnb_4bit_quant_type,
                bnb_4bit_use_double_quant=self._config.bnb_4bit_use_double_quant,
                bnb_4bit_compute_dtype=compute_dtype,
            )
            if self._config.load_in_4bit
            else None
        )

        try:
            # Load tokenizer
            self._tokenizer = AutoTokenizer.from_pretrained(
                model_id,
                trust_remote_code=True,
                padding_side="left",
            )

            # Load model quantized
            self._model = AutoModelForCausalLM.from_pretrained(
                model_id,
                quantization_config=bnb_config,
                device_map=self._config.device_map,
                trust_remote_code=True,
                torch_dtype=compute_dtype if not self._config.load_in_4bit else None,
            )

            # Đảm bảo pad_token được set
            if self._tokenizer.pad_token is None:
                self._tokenizer.pad_token = self._tokenizer.eos_token

            logger.info("✅ Load model %s thành công.", model_id)

            # Log thông tin VRAM
            if torch.cuda.is_available():
                allocated_gb = torch.cuda.memory_allocated() / 1024**3
                reserved_gb = torch.cuda.memory_reserved() / 1024**3
                logger.info("VRAM allocated: %.2f GB, reserved: %.2f GB", allocated_gb, reserved_gb)

        except Exception as exc:
            logger.error("❌ Không thể load model %s: %s", model_id, exc)
            raise RuntimeError(f"Không thể load model {model_id}") from exc

    # ------------------------------------------------------------------
    # Generate
    # ------------------------------------------------------------------
    def generate(
        self,
        prompt: str,
        max_new_tokens: int | None = None,
        temperature: float | None = None,
        system_prompt: str | None = None,
    ) -> str:
        """
        Sinh văn bản từ prompt.

        Input:
            prompt: str - Câu hỏi / prompt đầu vào.
            max_new_tokens: int | None - Số token tối đa sinh ra.
            temperature: float | None - Nhiệt độ sampling.
            system_prompt: str | None - System prompt tùy chỉnh.

        Output:
            str - Văn bản được sinh ra.

        Raises:
            RuntimeError: Nếu model chưa được load.
        """
        if not self.is_loaded:
            raise RuntimeError("Model chưa được load. Gọi .load() trước.")

        max_tokens = max_new_tokens or self._config.max_new_tokens
        temp = temperature if temperature is not None else self._config.temperature

        # Xây dựng chat message
        if system_prompt or "qwen" in self._config.model_id.lower():
            formatted_prompt = QWEN_CHAT_TEMPLATE.format(prompt=prompt)
            if system_prompt:
                formatted_prompt = formatted_prompt.replace(
                    "Bạn là trợ lý AI doanh nghiệp AegisAI.",
                    system_prompt,
                )
        else:
            formatted_prompt = PHI_CHAT_TEMPLATE.format(prompt=prompt)

        # Tokenize
        inputs = self._tokenizer(  # type: ignore[union-attr]
            formatted_prompt,
            return_tensors="pt",
            truncation=True,
            max_length=2048,
        ).to(self._model.device)  # type: ignore[union-attr]

        # Generate
        with torch.inference_mode():
            outputs = self._model.generate(  # type: ignore[union-attr]
                **inputs,
                max_new_tokens=max_tokens,
                temperature=temp,
                do_sample=self._config.do_sample or temp > 0.0,
                top_p=0.95,
                pad_token_id=self._tokenizer.pad_token_id,  # type: ignore[union-attr]
                eos_token_id=self._tokenizer.eos_token_id,  # type: ignore[union-attr]
            )

        # Decode — chỉ lấy phần tokens mới sinh
        input_len = inputs["input_ids"].shape[1]
        generated_ids = outputs[0][input_len:]
        response = self._tokenizer.decode(  # type: ignore[union-attr]
            generated_ids,
            skip_special_tokens=True,
        ).strip()

        logger.debug("Generated %d tokens.", len(generated_ids))
        return response

    def generate_stream(
        self,
        prompt: str,
        max_new_tokens: int | None = None,
        temperature: float | None = None,
        system_prompt: str | None = None,
    ) -> Iterator[str]:
        """Stream generated tokens one at a time.

        Uses TextIteratorStreamer running generation in a background thread
        so tokens are yielded as soon as they are decoded.
        """
        if not self.is_loaded:
            raise RuntimeError("Model chưa được load. Gọi .load() trước.")

        from threading import Thread

        max_tokens = max_new_tokens or self._config.max_new_tokens
        temp = temperature if temperature is not None else self._config.temperature

        # Build formatted prompt
        if system_prompt or "qwen" in self._config.model_id.lower():
            formatted_prompt = QWEN_CHAT_TEMPLATE.format(prompt=prompt)
            if system_prompt:
                formatted_prompt = formatted_prompt.replace(
                    "Bạn là trợ lý AI doanh nghiệp AegisAI.",
                    system_prompt,
                )
        else:
            formatted_prompt = PHI_CHAT_TEMPLATE.format(prompt=prompt)

        inputs = self._tokenizer(  # type: ignore[union-attr]
            formatted_prompt,
            return_tensors="pt",
            truncation=True,
            max_length=2048,
        ).to(self._model.device)  # type: ignore[union-attr]

        streamer = TextIteratorStreamer(
            self._tokenizer,  # type: ignore[arg-type]
            skip_prompt=True,
            skip_special_tokens=True,
        )

        gen_kwargs = {
            **inputs,
            "max_new_tokens": max_tokens,
            "temperature": temp,
            "do_sample": self._config.do_sample or temp > 0.0,
            "top_p": 0.95,
            "pad_token_id": self._tokenizer.pad_token_id,  # type: ignore[union-attr]
            "eos_token_id": self._tokenizer.eos_token_id,  # type: ignore[union-attr]
            "streamer": streamer,
        }

        thread = Thread(target=self._model.generate, kwargs=gen_kwargs)  # type: ignore[union-attr]
        thread.start()

        for token in streamer:
            yield token

        thread.join()

    # ------------------------------------------------------------------
    # Unload
    # ------------------------------------------------------------------
    def unload(self) -> None:
        """Giải phóng model khỏi bộ nhớ."""
        if self._model is not None:
            del self._model
            self._model = None
        if self._tokenizer is not None:
            del self._tokenizer
            self._tokenizer = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        logger.info("🧹 Model đã được giải phóng khỏi bộ nhớ.")


# ---------------------------------------------------------------------------
# Singleton helper
# ---------------------------------------------------------------------------
_engine_instance: LLMInferenceEngine | None = None


def get_llm_engine(config: LLMInferenceConfig | None = None) -> LLMInferenceEngine:
    """Lấy singleton LLMInferenceEngine."""
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = LLMInferenceEngine(config)
        _engine_instance.load()
    return _engine_instance