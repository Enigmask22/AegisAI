from dataclasses import dataclass


@dataclass(frozen=True)
class LlmProfile:
    name: str
    quantization: str
    max_context: int


LOCAL_8GB_PROFILE = LlmProfile(name="qwen-3b-instruct", quantization="nf4", max_context=2048)
