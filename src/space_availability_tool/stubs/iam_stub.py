"""S2-IAM interface stub: current user identity and site resolution.

Integration point: replace with the real S2-IAM identity/role/scope API.
"""
from __future__ import annotations

CURRENT_USER = {
    "member_id": "mem-demo-0001",
    "name": "张三（虚构）",
    "role": "员工",
    "site_id": "site-demo-0001",
}


def get_current_site() -> str:
    return CURRENT_USER["site_id"]
