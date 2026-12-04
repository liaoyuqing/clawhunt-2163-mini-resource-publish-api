"""请求 / 响应模型。

请求体字段全部可选，缺失项交由业务校验器处理，
以便 422 的 detail 能给出具体命中的字段名与错误码。
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class ResourceCreate(BaseModel):
    type: Optional[str] = None
    category: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    industry_tags: Optional[list[str]] = Field(default=None)
    images: Optional[list[str]] = Field(default=None)
    expire_days: Optional[int] = None
    prefill_log_id: Optional[str] = None
    action: Literal["save_draft", "submit"] = "save_draft"
    force: bool = False


class ResourceUpdate(BaseModel):
    type: Optional[str] = None
    category: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    industry_tags: Optional[list[str]] = None
    images: Optional[list[str]] = None
    expire_days: Optional[int] = None
    prefill_log_id: Optional[str] = None


class ResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    org_id: str
    site_id: str
    type: str
    category: str
    title: str
    description: str
    industry_tags: list[str]
    images: list[str]
    expire_days: int
    status: str
    prefill_log_id: Optional[str] = None
    force_submitted: bool