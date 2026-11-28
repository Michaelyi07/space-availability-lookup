"""Tool registry and executor-style entry (single entry point for all Q&A tests)."""
from __future__ import annotations

from . import tool
from .schemas import LookupArgs

TOOL_REGISTRY: dict[str, dict] = {
    "space_availability_lookup": {
        "name": "space_availability_lookup",
        "readonly": True,
        "description": (
            "查询空间房源与会议室空闲时段（只读）。会议室返回满足条件的房间与空闲时段"
            "（最多 10 间）；开放工位与独立办公室返回可用数量、可入驻日期与面积区间。"
            "本工具不提供预订能力，预订走正常流程。不提供任何价格信息，价格以报价单为准。"
        ),
        "handler": tool.lookup,
        "price_question_handler": tool.price_question_response,
    }
}

INVALID_ARGS = "INVALID_ARGS"
_downstream_calls: list[tuple] = []  # spy: records every downstream stub invocation (name, args)


def record_downstream(name: str, *args) -> None:
    _downstream_calls.append((name, args))


def execute(tool_name: str, args: dict) -> dict:
    """Executor entry: validate -> dispatch. Invalid args never reach the stubs."""
    spec = TOOL_REGISTRY.get(tool_name)
    if spec is None:
        raise KeyError(f"unknown tool: {tool_name}")
    try:
        parsed = LookupArgs(**args)
    except ValueError as exc:
        return {"status": INVALID_ARGS, "error": str(exc)}
    try:
        return {"status": "ok", "data": spec["handler"](parsed)}
    except ValueError as exc:
        # handler-level validation (e.g. feature dictionary membership)
        return {"status": INVALID_ARGS, "error": str(exc)}


def answer_price_question() -> dict:
    """Fixed branch when the user asks about pricing."""
    return TOOL_REGISTRY["space_availability_lookup"]["price_question_handler"]()
