"""QLoRA Fine-tuning script dành cho mô hình sinh văn bản (LLM – Instructor/SFT).

Script này thực hiện:
1. Load mô hình nền (base model) ở chế độ 4bit quantization (bitsandbytes NF4).
2. Gắn LoRA adapter (rank 16, alpha 32) cho tất cả linear layers.
3. Fine-tune trên tập dataset dạng alpaca/instruction (JSONL).
4. Merge adapter weights vào base model và lưu về định dạng HuggingFace.

Yêu cầu phần cứng:
- GPU VRAM: ≥ 12 GB (RTX 3060, A10, T4 16GB) – đã test với batch_size=1, max_seq_len=512.
- Thời gian ước tính: ~30-45 phút cho 5000 samples trên RTX 4090.

Usage:
    python training/llm_sft/train_qlora.py \
        --config training/llm_sft/config/qlora_qwen2.5_3b.yaml

"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass, field
from pathlib import Path

import torch
import yaml
from datasets import Dataset, load_dataset
from peft import (
    LoraConfig,
    PeftModel,
    TaskType,
    get_peft_model,
    prepare_model_for_kbit_training,
)
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments,
)
from trl import DataCollatorForCompletionOnlyLM, SFTTrainer

# Thêm project root vào PYTHONPATH
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


# ---------------------------------------------------------------------------
# DataClasses
# ---------------------------------------------------------------------------
@dataclass
class QLoRAConfig:
    """Cấu hình QLoRA và training (đọc từ file YAML)."""

    # Model
    model_name_or_path: str = "Qwen/Qwen2.5-3B-Instruct"
    use_flash_attention_2: bool = False
    trust_remote_code: bool = True

    # Quantization (4bit)
    load_in_4bit: bool = True
    bnb_4bit_quant_type: str = "nf4"
    bnb_4bit_use_double_quant: bool = True
    bnb_4bit_compute_dtype: str = "bfloat16"

    # LoRA
    lora_r: int = 16
    lora_alpha: int = 32
    lora_dropout: float = 0.05
    lora_target_modules: list[str] = field(default_factory=lambda: [
        "q_proj", "k_proj", "v_proj", "o_proj",
        "gate_proj", "up_proj", "down_proj",
    ])

    # Dataset
    dataset_path: str = "data/training/alpaca_enterprise.jsonl"
    max_seq_length: int = 512
    packing: bool = False
    response_template: str = "### Response:"

    # Training hyperparams
    output_dir: str = "./models/qlora-enterprise-copilot"
    num_train_epochs: int = 3
    per_device_train_batch_size: int = 1
    gradient_accumulation_steps: int = 4
    learning_rate: float = 2e-4
    lr_scheduler_type: str = "cosine"
    warmup_ratio: float = 0.03
    logging_steps: int = 10
    save_steps: int = 200
    save_total_limit: int = 2
    bf16: bool = True
    fp16: bool = False
    optim: str = "paged_adamw_8bit"
    max_grad_norm: float = 0.3
    weight_decay: float = 0.001
    seed: int = 42
    dataloader_num_workers: int = 0
    remove_unused_columns: bool = False
    report_to: str = "none"

    # Merging
    merge_before_save: bool = True

    @classmethod
    def from_yaml(cls, yaml_path: str) -> QLoRAConfig:
        """Load config từ file YAML."""
        with open(yaml_path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls(**data)


# ---------------------------------------------------------------------------
# Core Training Pipeline
# ---------------------------------------------------------------------------
class QLoRATrainer:
    """Pipeline huấn luyện QLoRA cho LLM."""

    def __init__(self, config: QLoRAConfig) -> None:
        """
        Input:
            config: QLoRAConfig - Cấu hình huấn luyện.

        Flow:
            1. Validate config.
            2. Chuẩn bị output directory.
        """
        self._config = config
        self._validate_config()

        # Tạo output dir
        Path(self._config.output_dir).mkdir(parents=True, exist_ok=True)

    def _validate_config(self) -> None:
        """Kiểm tra tính hợp lệ của config."""
        if self._config.load_in_4bit and not torch.cuda.is_available():
            raise RuntimeError("4bit quantization yêu cầu CUDA GPU.")
        if self._config.packing and self._config.max_seq_length > 2048:
            logger.warning("Packing với max_seq_length lớn có thể gây OOM.")

    # ------------------------------------------------------------------
    # Steps
    # ------------------------------------------------------------------
    def load_model_and_tokenizer(self) -> tuple[AutoModelForCausalLM, AutoTokenizer]:
        """
        Load base model với 4bit quantization.

        Output:
            (model, tokenizer) - Model đã quantize và tokenizer tương ứng.
        """
        logger.info("Đang load model: %s", self._config.model_name_or_path)

        # Quantization config
        compute_dtype = torch.bfloat16 if self._config.bnb_4bit_compute_dtype == "bfloat16" else torch.float16
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=self._config.load_in_4bit,
            bnb_4bit_quant_type=self._config.bnb_4bit_quant_type,
            bnb_4bit_use_double_quant=self._config.bnb_4bit_use_double_quant,
            bnb_4bit_compute_dtype=compute_dtype,
        )

        # Model
        model = AutoModelForCausalLM.from_pretrained(
            self._config.model_name_or_path,
            quantization_config=bnb_config,
            device_map="auto",
            trust_remote_code=self._config.trust_remote_code,
            use_flash_attention_2=self._config.use_flash_attention_2,
            torch_dtype="auto",
        )

        # Tokenizer
        tokenizer = AutoTokenizer.from_pretrained(
            self._config.model_name_or_path,
            trust_remote_code=self._config.trust_remote_code,
        )

        # Set pad_token nếu chưa có
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token

        # Enable gradient checkpointing và prepare cho k-bit training
        model.gradient_checkpointing_enable()
        model = prepare_model_for_kbit_training(model)

        logger.info("✅ Model & tokenizer loaded.")
        return model, tokenizer

    def prepare_lora(self, model: AutoModelForCausalLM) -> PeftModel:
        """
        Gắn LoRA adapter vào base model.

        Input:
            model: AutoModelForCausalLM - Base model đã quantize.

        Output:
            PeftModel - Model với LoRA adapter.
        """
        logger.info("Đang gắn LoRA adapter (r=%d, alpha=%d)...",
                     self._config.lora_r, self._config.lora_alpha)

        lora_config = LoraConfig(
            r=self._config.lora_r,
            lora_alpha=self._config.lora_alpha,
            lora_dropout=self._config.lora_dropout,
            target_modules=self._config.lora_target_modules,
            bias="none",
            task_type=TaskType.CAUSAL_LM,
        )

        peft_model = get_peft_model(model, lora_config)
        peft_model.print_trainable_parameters()

        logger.info("✅ LoRA adapter gắn thành công.")
        return peft_model

    def load_dataset(self, tokenizer: AutoTokenizer) -> Dataset:
        """
        Load và format dataset cho SFT.

        Input:
            tokenizer: Tokenizer để format.

        Output:
            Dataset - Dataset đã được format.

        Format mong đợi: JSONL với mỗi dòng là dict:
            {"instruction": "...", "input": "...", "output": "..."}
        """
        ds_path = self._config.dataset_path
        logger.info("Đang load dataset: %s", ds_path)

        if not Path(ds_path).exists():
            raise FileNotFoundError(f"Dataset file không tồn tại: {ds_path}")

        dataset = load_dataset("json", data_files=ds_path, split="train")

        # Format sang dạng alpaca prompt
        def format_alpaca(example: dict[str, str]) -> dict[str, str]:
            instruction = example.get("instruction", "")
            input_text = example.get("input", "")
            output = example.get("output", "")

            if input_text:
                prompt = (
                    "### Instruction:\n"
                    f"{instruction}\n\n"
                    "### Input:\n"
                    f"{input_text}\n\n"
                    "### Response:\n"
                )
            else:
                prompt = (
                    "### Instruction:\n"
                    f"{instruction}\n\n"
                    "### Response:\n"
                )

            return {"text": prompt + output}

        dataset = dataset.map(format_alpaca, remove_columns=dataset.column_names)
        logger.info("✅ Dataset loaded: %d samples.", len(dataset))
        return dataset

    def train(self, model: PeftModel, tokenizer: AutoTokenizer, dataset: Dataset) -> None:
        """
        Chạy vòng lặp huấn luyện SFT.

        Input:
            model: PeftModel - Model với LoRA adapter.
            tokenizer: AutoTokenizer - Tokenizer.
            dataset: Dataset - Dataset đã format.
        """
        logger.info("🚀 Bắt đầu huấn luyện SFT với QLoRA...")

        training_args = TrainingArguments(
            output_dir=self._config.output_dir,
            num_train_epochs=self._config.num_train_epochs,
            per_device_train_batch_size=self._config.per_device_train_batch_size,
            gradient_accumulation_steps=self._config.gradient_accumulation_steps,
            learning_rate=self._config.learning_rate,
            lr_scheduler_type=self._config.lr_scheduler_type,
            warmup_ratio=self._config.warmup_ratio,
            logging_steps=self._config.logging_steps,
            save_steps=self._config.save_steps,
            save_total_limit=self._config.save_total_limit,
            bf16=self._config.bf16,
            fp16=self._config.fp16,
            optim=self._config.optim,
            max_grad_norm=self._config.max_grad_norm,
            weight_decay=self._config.weight_decay,
            seed=self._config.seed,
            dataloader_num_workers=self._config.dataloader_num_workers,
            remove_unused_columns=self._config.remove_unused_columns,
            report_to=self._config.report_to,
        )

        # Data collator cho completion-only LM (chỉ tính loss trên phần response)
        response_template = self._config.response_template
        collator = DataCollatorForCompletionOnlyLM(
            response_template=response_template,
            tokenizer=tokenizer,
        )

        trainer = SFTTrainer(
            model=model,
            args=training_args,
            train_dataset=dataset,
            tokenizer=tokenizer,
            max_seq_length=self._config.max_seq_length,
            packing=self._config.packing,
            data_collator=collator,
        )

        # Train
        trainer.train()

        # Save
        logger.info("Đang lưu model...")
        trainer.save_model(self._config.output_dir)
        tokenizer.save_pretrained(self._config.output_dir)

        # Save training lineage manifest
        self._save_lineage_manifest()

        logger.info("✅ Huấn luyện hoàn tất. Model lưu tại: %s", self._config.output_dir)

        # Merge và save nếu yêu cầu
        if self._config.merge_before_save:
            self._merge_and_save(model, tokenizer)

    def _save_lineage_manifest(self) -> None:
        """Save training lineage: dataset hash, git SHA, config snapshot, timestamp."""
        import hashlib
        from datetime import UTC, datetime

        manifest: dict[str, object] = {
            "model_name_or_path": self._config.model_name_or_path,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        ds_path = Path(self._config.dataset_path)
        if ds_path.exists():
            manifest["dataset_file"] = str(ds_path)
            manifest["dataset_sha256"] = hashlib.sha256(
                ds_path.read_bytes()
            ).hexdigest()
            manifest["dataset_num_samples"] = sum(
                1 for _ in open(ds_path, encoding="utf-8")
            )

        try:
            import subprocess
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode == 0:
                manifest["git_sha"] = result.stdout.strip()
        except Exception:
            manifest["git_sha"] = "unavailable"

        manifest["config"] = {
            k: v for k, v in self._config.__dict__.items()
            if not k.startswith("_")
        }

        manifest_path = Path(self._config.output_dir) / "lineage_manifest.json"
        manifest_path.write_text(
            __import__("json").dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        logger.info("Lineage manifest saved to: %s", manifest_path)

    def _merge_and_save(self, peft_model: PeftModel, tokenizer: AutoTokenizer) -> None:
        """
        Merge LoRA weights vào base model và lưu thành model hoàn chỉnh.

        Input:
            peft_model: PeftModel - Model với LoRA adapter.
            tokenizer: Tokenizer.
        """
        merge_output_dir = f"{self._config.output_dir}_merged"
        logger.info("Đang merge LoRA adapter vào base model -> %s", merge_output_dir)

        # Merge
        merged_model = peft_model.merge_and_unload()

        # Save
        merged_model.save_pretrained(merge_output_dir, safe_serialization=True)
        tokenizer.save_pretrained(merge_output_dir)

        logger.info("✅ Merged model saved at: %s", merge_output_dir)

    # ------------------------------------------------------------------
    # Orchestration
    # ------------------------------------------------------------------
    def run(self) -> None:
        """
        Chạy toàn bộ pipeline: load -> lora -> dataset -> train.

        Flow:
            1. Load model + tokenizer.
            2. Prepare LoRA.
            3. Load dataset.
            4. Train.
            5. Merge & Save.
        """
        logger.info("=" * 60)
        logger.info("   AegisAI QLoRA Training Pipeline")
        logger.info("=" * 60)

        model, tokenizer = self.load_model_and_tokenizer()
        peft_model = self.prepare_lora(model)
        dataset = self.load_dataset(tokenizer)
        self.train(peft_model, tokenizer, dataset)

        logger.info("🎉 Pipeline completed thành công!")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> None:
    """Entry point for CLI."""
    import argparse

    parser = argparse.ArgumentParser(
        description="QLoRA Fine-tuning cho LLM Enterprise Copilot",
    )
    parser.add_argument(
        "--config",
        type=str,
        default="training/llm_sft/config/qlora_qwen2.5_3b.yaml",
        help="Đường dẫn file config YAML.",
    )
    parser.add_argument(
        "--merge-only",
        type=str,
        default=None,
        help="Chỉ merge adapter từ checkpoint đã có (đường dẫn tới checkpoint).",
    )

    args = parser.parse_args()

    if args.merge_only:
        logger.info("Chế độ merge-only: %s", args.merge_only)
        # TODO: implement merge-only mode
        return

    config = QLoRAConfig.from_yaml(args.config)
    trainer = QLoRATrainer(config)
    trainer.run()


if __name__ == "__main__":
    main()