"""初始化标签字典等基础数据（幂等）。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import MiniIndustryTag

DEFAULT_INDUSTRY_TAGS: tuple[str, ...] = (
    "零售", "餐饮", "教育", "制造", "物流", "医疗", "金融", "文旅", "科技", "企业服务",
)


def seed_default_data(db: Session) -> None:
    """幂等地写入行业标签字典。"""
    existing = db.scalar(select(func.count()).select_from(MiniIndustryTag))
    if existing:
        return
    now = datetime.utcnow()
    for tag in DEFAULT_INDUSTRY_TAGS:
        db.add(
            MiniIndustryTag(
                org_id="__dictionary__",
                site_id="__dictionary__",
                created_by="system",
                tag=tag,
                created_at=now,
                updated_at=now,
            )
        )
    db.commit()
