from ai.orchestrator.models import ExecutionPlan, PlanStep


class PlannerAgent:
    def build_plan(self, query: str, intent: str) -> ExecutionPlan:
        steps = [
            PlanStep(name="intent", detail=f"Xác định intent cho câu hỏi: {intent}"),
            PlanStep(name="retrieve", detail="Truy xuất tài liệu phù hợp theo quyền truy cập"),
            PlanStep(name="action", detail=f"Kích hoạt tool chain cho intent: {intent}"),
            PlanStep(name="critic", detail="Đánh giá grounding trước khi phản hồi"),
        ]
        if "contract" in query.lower():
            steps.insert(2, PlanStep(name="vlm", detail="Gọi VLM nếu có tài liệu scan/hình ảnh"))
        return ExecutionPlan(steps=steps)
