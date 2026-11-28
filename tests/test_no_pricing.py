"""AC2: no price-class fields, no currency symbols, no 元 in any result payload.

Type-level absence: the response builders never emit price fields; the test
greps the full serialized payloads of all three kinds across all fixtures.
"""
import json
import re

from space_availability_tool import registry, tool

TOOL = "space_availability_lookup"
FORBIDDEN = ["¥", "$", "€", "£", "元", "price", "amount", "fee", "cost", "租金", "单价"]

PAYLOAD_ARGS = [
    {"kind": "meeting_room", "date": "2026-12-01", "time_range": ["10:00", "11:30"]},
    {"kind": "meeting_room", "date": "2026-12-01", "time_range": ["14:00", "16:00"],
     "min_capacity": 12, "features": ["视频会议"]},
    {"kind": "workstation", "date": "2026-12-01"},
    {"kind": "workstation", "date": "2026-12-01", "site_id": "site-demo-0002"},
    {"kind": "private_office", "date": "2026-12-01"},
    {"kind": "private_office", "date": "2026-12-01", "site_id": "site-demo-0002"},
]


def test_no_price_keys_or_symbols_in_serialized_results():
    for args in PAYLOAD_ARGS:
        r = registry.execute(TOOL, args)
        assert r["status"] == "ok"
        payload = json.dumps(r["data"], ensure_ascii=False).lower()
        for token in FORBIDDEN:
            assert token.lower() not in payload, f"{token} leaked for {args['kind']}"


def test_price_question_returns_fixed_line_and_empty_results():
    r = registry.answer_price_question()
    assert r["results"] == []
    assert r["notice"] == tool.PRICE_QUESTION_ANSWER
    assert "价格以报价单为准" in r["notice"]
    assert "招商 AI" in r["notice"]
    # notice is a fixed string, never a computed amount
    assert not re.search(r"[\d]+[,，]?\d*\s*元", r["notice"])


def test_notice_branch_never_enters_result_payloads():
    """The fixed notice string belongs to the clarification branch only; the
    lookup payloads must not contain it (no conflation)."""
    r = registry.execute(TOOL, {"kind": "workstation", "date": "2026-12-01"})
    payload = json.dumps(r["data"], ensure_ascii=False)
    assert tool.PRICE_QUESTION_ANSWER not in payload
