"""业务表模型。

统一约定：所有业务表带 id(UUID) / org_id / site_id / created_at /
created_by / updated_at / deleted_at（软删除）。
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.utcnow()


class TimestampMixin:
    """统一审计字段。"""

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    org_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    site_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False, default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now, onupdate=_now)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class MiniResource(Base, TimestampMixin):
    """会员空间资源。"""

    __tablename__ = "mini_resources"

    type: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    industry_tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    images: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    expire_days: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft", index=True)
    prefill_log_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    force_submitted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class MiniResourceFile(Base, TimestampMixin):
    """本人上传的文件登记表，用于校验 images 必须是本人上传的文件 id。"""

    __tablename__ = "mini_resource_files"

    file_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)


class MiniIndustryTag(Base, TimestampMixin):
    """行业标签字典。"""

    __tablename__ = "mini_industry_tags"

    tag: Mapped[str] = mapped_column(String(64), nullable=False, index=True)


class MiniPrefillLog(Base, TimestampMixin):
    """预填记录，提交成功后回填 adopted=true。"""

    __tablename__ = "mini_prefill_logs"

    prefill_log_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    adopted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class MiniResourceSubmitLog(Base, TimestampMixin):
    """提交日志：用于每日提交计数与历史标题比对。"""

    __tablename__ = "mini_resource_submit_log"

    resource_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    submit_date: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    force_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
