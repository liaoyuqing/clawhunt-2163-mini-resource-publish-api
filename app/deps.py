"""认证：可注入的当前企业上下文。

通过请求头 X-Org-Id / X-Site-Id / X-Actor 注入当前企业上下文，
测试使用固定虚构企业，不写真实租户数据。
"""
from __future__ import annotations

from dataclasses import dataclass

from fastapi import Header, HTTPException


@dataclass(frozen=True)
class EnterpriseContext:
    org_id: str
    site_id: str
    actor: str


def get_current_enterprise(
    x_org_id: str | None = Header(default=None, alias="X-Org-Id"),
    x_site_id: str | None = Header(default=None, alias="X-Site-Id"),
    x_actor: str | None = Header(default=None, alias="X-Actor"),
) -> EnterpriseContext:
    if not x_org_id or not x_site_id:
        raise HTTPException(
            status_code=401,
            detail={"code": "UNAUTHENTICATED", "message": "缺少 X-Org-Id / X-Site-Id 认证头"},
        )
    return EnterpriseContext(org_id=x_org_id, site_id=x_site_id, actor=x_actor or "system")
