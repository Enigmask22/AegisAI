from collections.abc import Callable

ToolHandler = Callable[[str], str]


class ToolRegistry:
    def __init__(self, handlers: dict[str, ToolHandler]) -> None:
        self._handlers = handlers

    @classmethod
    def default_registry(cls) -> "ToolRegistry":
        handlers: dict[str, ToolHandler] = {
            "crm_get_account": lambda q: f"CRM account context fetched for: {q}",
            "crm_get_pipeline": lambda q: f"CRM pipeline summary fetched for: {q}",
            "kb_search": lambda q: f"KB search executed for: {q}",
            "ticket_create": lambda q: f"Ticket drafted for: {q}",
            "policy_check": lambda q: f"Policy check executed for: {q}",
            "doc_parse_vlm": lambda q: f"VLM parse prepared for: {q}",
        }
        return cls(handlers=handlers)

    def run(self, tool_name: str, query: str) -> str:
        handler = self._handlers.get(tool_name)
        if handler is None:
            return ""
        return handler(query)
