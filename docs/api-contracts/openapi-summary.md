# API Contracts Summary

## Required Headers (protected endpoints)

- X-User-Role
- X-Tenant-Id
- X-User-Id (optional)

## POST /api/v1/insights/accounts/{account_id}

Input body:

```json
{
  "window_days": 30
}
```

Output fields:

- summary
- risk_level
- opportunities
- recommended_actions
- evidence_refs

## POST /api/v1/chat/query

Input body:

```json
{
  "user_id": "user_001",
  "query": "Need support escalation",
  "context_scope": "internal",
  "tool_mode": "auto"
}
```

Output fields:

- answer
- citations
- tools_used
- confidence

## POST /api/v1/intent/classify

Input body:

```json
{
  "text": "Contract renewal term"
}
```

Output fields:

- intent
- score
- route_target

## POST /api/v1/vlm/analyze

Input body:

```json
{
  "image_or_pdf": "contract_scan.pdf",
  "question": "Điều khoản gia hạn?"
}
```

Output fields:

- extracted_text
- answer
- bbox_refs
- confidence

## GET /api/v1/metrics

Output:

- Prometheus metrics payload dạng text/plain.
- Bao gồm `http_requests_total`, `http_request_duration_seconds`, `aegis_rag_grounded_rate`, `aegis_intent_route_accuracy`.
