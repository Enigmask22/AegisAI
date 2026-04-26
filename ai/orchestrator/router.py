class RouteEngine:
    def __init__(self) -> None:
        self._intent_to_tools: dict[str, list[str]] = {
            "product_question": ["kb_search", "policy_check"],
            "contract_issue": ["doc_parse_vlm", "policy_check", "ticket_create"],
            "support_escalation": ["ticket_create", "kb_search"],
            "sales_follow_up": ["crm_get_account", "crm_get_pipeline", "kb_search"],
        }

    def select_tools(self, intent: str, tool_mode: str) -> list[str]:
        if tool_mode == "off":
            return []
        if tool_mode == "strict":
            return self._intent_to_tools.get(intent, ["kb_search"])
        selected = self._intent_to_tools.get(intent, ["kb_search"])
        return selected[:2] if len(selected) > 2 else selected
