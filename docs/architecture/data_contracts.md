# Data Contracts

## 1. account_signal

Mục tiêu: Chuẩn hóa tín hiệu account cho GTM insight.

Schema:

- account_id: string
- company_size: integer
- engagement_score: float, range [0,1]
- deal_velocity_30d: float, range [0,1]
- renewal_risk_score: float, range [0,1]
- updated_at: string (ISO8601)

Validation:

- account_id bắt buộc, không rỗng.
- score fields nằm trong [0,1].
- updated_at bắt buộc dùng UTC.

## 2. knowledge_chunk

Mục tiêu: Dữ liệu chunk cho indexing và retrieval.

Schema:

- chunk_id: string
- source_id: string
- content: string
- embedding: array<float> (optional ở local profile)
- pii_masked: boolean
- access_scope: enum(internal, confidential)

Validation:

- content không rỗng.
- access_scope hợp lệ.
- pii_masked phải true trước khi đưa vào index production.

## 3. intent_dataset_row

Mục tiêu: Dữ liệu huấn luyện classifier intent.

Schema:

- text: string
- intent_label: enum(product_question, contract_issue, support_escalation, sales_follow_up)
- language: string
- metadata: object (optional)

Validation:

- text có độ dài >= 3.
- intent_label thuộc danh mục chuẩn.

## 4. vlm_sample

Mục tiêu: Dữ liệu đánh giá/học cho tác vụ VLM.

Schema:

- image_path: string
- question: string
- expected_answer: string
- task_type: enum(ocr_qa, contract_clause, chart_reasoning)

Validation:

- image_path phải tồn tại trong dataset manifest.
- expected_answer không rỗng.
