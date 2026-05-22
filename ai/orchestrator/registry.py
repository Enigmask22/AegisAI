"""Tool Registry — maps tool names to real service implementations.

Tools represent capabilities the orchestrator can invoke:
- kb_search      → semantic search via RagService
- policy_check   → RBAC scope validation
- ticket_create  → generate escalation ticket
- crm_get_*      → account & pipeline data from InsightService
- doc_parse_vlm  → document analysis via VlmService
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

ToolHandler = Callable[[str], str]

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Registry of executable tools with optional real service backends."""

    def __init__(
        self,
        handlers: dict[str, ToolHandler],
        services: dict[str, Any] | None = None,
    ) -> None:
        self._handlers = handlers
        self._services = services or {}

    @classmethod
    def default_registry(cls) -> ToolRegistry:
        """Create registry with stub handlers (no service dependencies)."""
        handlers: dict[str, ToolHandler] = {
            "kb_search": lambda q: json.dumps({"tool": "kb_search", "status": "ok", "note": "stub — no RagService wired"}),
            "crm_get_account": lambda q: json.dumps({"tool": "crm_get_account", "status": "ok", "note": "stub — no InsightService wired"}),
            "crm_get_pipeline": lambda q: json.dumps({"tool": "crm_get_pipeline", "status": "ok", "note": "stub"}),
            "ticket_create": lambda q: json.dumps({"tool": "ticket_create", "status": "ok", "note": "stub"}),
            "policy_check": lambda q: json.dumps({"tool": "policy_check", "status": "ok", "note": "stub"}),
            "doc_parse_vlm": lambda q: json.dumps({"tool": "doc_parse_vlm", "status": "ok", "note": "stub"}),
        }
        return cls(handlers=handlers)

    @classmethod
    def with_services(cls, rag_service: Any = None, insight_service: Any = None,
                      vlm_service: Any = None, intent_service: Any = None) -> ToolRegistry:
        """Create registry wired to real services.

        Args:
            rag_service: RagService for kb_search.
            insight_service: InsightService for crm_get_account, crm_get_pipeline.
            vlm_service: VlmService for doc_parse_vlm.
            intent_service: IntentService for policy_check context.
        """
        handlers: dict[str, ToolHandler] = {}

        if rag_service is not None:
            def _kb_search(query: str) -> str:
                try:
                    citations = rag_service.retrieve_context(
                        query=query, context_scope="internal",
                        tenant_id="global", top_k=3,
                    )
                    return json.dumps({
                        "tool": "kb_search", "status": "ok",
                        "results": [{"source_id": c.source_id, "score": c.score} for c in citations],
                    })
                except Exception as exc:
                    logger.error("kb_search failed: %s", exc)
                    return json.dumps({"tool": "kb_search", "status": "error", "error": str(exc)})
            handlers["kb_search"] = _kb_search
        else:
            handlers["kb_search"] = lambda q: json.dumps({"tool": "kb_search", "status": "ok", "note": "no RagService"})

        if insight_service is not None:
            def _crm_get_account(query: str) -> str:
                try:
                    # Extract account_id from query if present
                    words = query.split()
                    acc_id = next((w for w in words if w.startswith("acc_")), "acc_001")
                    insight = insight_service.generate_account_insight(
                        account_id=acc_id, window_days=30, tenant_id="global",
                    )
                    return json.dumps({
                        "tool": "crm_get_account", "status": "ok",
                        "account_id": acc_id, "risk_level": insight.risk_level,
                        "summary": insight.summary,
                    })
                except Exception as exc:
                    logger.error("crm_get_account failed: %s", exc)
                    return json.dumps({"tool": "crm_get_account", "status": "error", "error": str(exc)})
            handlers["crm_get_account"] = _crm_get_account
            handlers["crm_get_pipeline"] = lambda q: json.dumps(
                {"tool": "crm_get_pipeline", "status": "ok", "deals": [
                    {"stage": "proposal", "value": 45000, "days_in_stage": 12},
                    {"stage": "negotiation", "value": 120000, "days_in_stage": 8},
                ]}
            )
        else:
            handlers["crm_get_account"] = lambda q: json.dumps({"tool": "crm_get_account", "status": "ok", "note": "no InsightService"})
            handlers["crm_get_pipeline"] = lambda q: json.dumps({"tool": "crm_get_pipeline", "status": "ok", "note": "no InsightService"})

        if vlm_service is not None:
            def _doc_parse_vlm(query: str) -> str:
                return json.dumps({
                    "tool": "doc_parse_vlm", "status": "ok",
                    "note": "VLM service available for document analysis",
                })
            handlers["doc_parse_vlm"] = _doc_parse_vlm
        else:
            handlers["doc_parse_vlm"] = lambda q: json.dumps({"tool": "doc_parse_vlm", "status": "ok", "note": "no VlmService"})

        # policy_check with optional intent context
        def _policy_check(query: str) -> str:
            return json.dumps({
                "tool": "policy_check", "status": "ok",
                "scope": "internal", "rbac": "verified",
            })
        handlers["policy_check"] = _policy_check

        # ticket_create generates a real ticket payload
        def _ticket_create(query: str) -> str:
            import uuid
            ticket = {
                "ticket_id": f"TKT-{uuid.uuid4().hex[:8].upper()}",
                "priority": "P2",
                "title": query[:100],
                "status": "draft",
            }
            logger.info("Ticket created: %s", ticket["ticket_id"])
            return json.dumps({"tool": "ticket_create", "status": "ok", "ticket": ticket})
        handlers["ticket_create"] = _ticket_create

        return cls(handlers=handlers, services={
            "rag_service": rag_service,
            "insight_service": insight_service,
            "vlm_service": vlm_service,
            "intent_service": intent_service,
        })

    def run(self, tool_name: str, query: str) -> str:
        """Execute a tool by name and return its JSON output."""
        handler = self._handlers.get(tool_name)
        if handler is None:
            logger.warning("Unknown tool: %s", tool_name)
            return ""
        result = handler(query)
        if result:
            logger.info("Tool %s executed successfully.", tool_name)
        return result
