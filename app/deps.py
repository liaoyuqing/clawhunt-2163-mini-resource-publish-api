"""认证：可注入的当前企业上下文。

本模块只提供「当前企业上下文」这一**依赖注入接缝**：业务层永远只认
EnterpriseContext，不读请求头。生产环境应把本依赖换成平台统一网关的身份解析器
（JWT / Session），由服务端从已验签的凭据里取出 org_id 与 site_id 再构造
EnterpriseContext；请求头版本仅用于本地联调与自动化测试的夹具替换。

关键点：即便上下文被伪造，越权也拿不到数据——所有资源查询都会同时按
org_id 过滤（见 service.get_resource），跨企业访问统一返回 404 而不是 403，
不泄露资源是否存在；文件归属校验同样按 org_id 过滤。
"""
from __future__ import annotations

from dataclasses import dataclass

from fastapi import Header, HTTPException


@dataclass(frozen=True)
class EnterpriseContext:
    """当前企业上下文。生产由验签后的身份解析器构造，测试可替换为固定虚构企业。"""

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
