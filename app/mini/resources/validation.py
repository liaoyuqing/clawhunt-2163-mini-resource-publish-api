"""资源字段校验器。

返回 422 时 detail 必须给出具体命中的字段名与错误码，
便于调用方定位是哪一项不合规。
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import MiniIndustryTag, MiniResourceFile

# 8 个资源分类（虚构字典）
RESOURCE_CATEGORIES: tuple[str, ...] = (
    "membership", "course", "activity", "goods",
    "document", "service", "task", "reward",
)

EXPIRE_DAYS_ALLOWED: frozenset[int] = frozenset({30, 60, 90})


@dataclass(frozen=True)
class FieldError:
    field: str
    code: str
    message: str

    def to_dict(self) -> dict:
        return {"field": self.field, "code": self.code, "message": self.message}


def _allowed_tags(db: Session) -> set[str]:
    rows = db.scalars(
        select(MiniIndustryTag.tag).where(MiniIndustryTag.deleted_at.is_(None))
    ).all()
    return set(rows)


def _allowed_files(db: Session, org_id: str) -> set[str]:
    rows = db.scalars(
        select(MiniResourceFile.file_id).where(
            MiniResourceFile.org_id == org_id,
            MiniResourceFile.deleted_at.is_(None),
        )
    ).all()
    return set(rows)


def validate_resource(db: Session, org_id: str, data: dict, partial: bool = False) -> list[FieldError]:
    """校验资源字段，返回全部命中错误（按字段顺序）。

    partial=True 时（编辑场景）只校验本次实际传入的字段。
    """
    errors: list[FieldError] = []

    def present(field: str) -> bool:
        return (not partial) or (field in data and data[field] is not None)

    # type
    if present("type"):
        value = data.get("type")
        if value is None or not str(value).strip():
            errors.append(FieldError("type", "MISSING_TYPE", "type 为必填项，不能为空"))

    # category
    if present("category"):
        value = data.get("category")
        if value is None or not str(value).strip():
            errors.append(FieldError("category", "MISSING_CATEGORY", "category 为必填项，不能为空"))
        elif value not in RESOURCE_CATEGORIES:
            errors.append(
                FieldError("category", "INVALID_CATEGORY", "category 必须属于 8 个分类之一")
            )

    # title
    if present("title"):
        value = data.get("title")
        if value is None:
            errors.append(FieldError("title", "MISSING_TITLE", "title 为必填项，不能为空"))
        else:
            length = len(str(value))
            if not (settings.title_min_len <= length <= settings.title_max_len):
                errors.append(
                    FieldError(
                        "title",
                        "INVALID_TITLE_LENGTH",
                        f"title 长度需在 {settings.title_min_len}-{settings.title_max_len} 字之间，当前 {length} 字",
                    )
                )

    # description
    if present("description"):
        value = data.get("description")
        if value is None:
            errors.append(FieldError("description", "MISSING_DESCRIPTION", "description 为必填项，不能为空"))
        else:
            length = len(str(value))
            if not (settings.description_min_len <= length <= settings.description_max_len):
                errors.append(
                    FieldError(
                        "description",
                        "INVALID_DESCRIPTION_LENGTH",
                        f"description 长度需在 {settings.description_min_len}-{settings.description_max_len} 字之间，当前 {length} 字",
                    )
                )

    # industry_tags
    if present("industry_tags"):
        value = data.get("industry_tags")
        if value is None:
            errors.append(FieldError("industry_tags", "INVALID_INDUSTRY_TAGS", "industry_tags 必须是字符串列表"))
        elif not isinstance(value, list) or any(not isinstance(t, str) for t in value):
            errors.append(FieldError("industry_tags", "INVALID_INDUSTRY_TAGS", "industry_tags 必须是字符串列表"))
        elif len(value) > settings.max_industry_tags:
            errors.append(
                FieldError(
                    "industry_tags",
                    "TOO_MANY_INDUSTRY_TAGS",
                    f"industry_tags 最多 {settings.max_industry_tags} 个",
                )
            )
        else:
            allowed = _allowed_tags(db)
            for tag in value:
                if tag not in allowed:
                    errors.append(
                        FieldError("industry_tags", "INVALID_INDUSTRY_TAGS", f"industry_tags 中的 {tag} 不在标签字典中")
                    )
                    break

    # images
    if present("images"):
        value = data.get("images")
        if value is None:
            errors.append(FieldError("images", "INVALID_IMAGES", "images 必须是字符串列表"))
        elif not isinstance(value, list) or any(not isinstance(i, str) for i in value):
            errors.append(FieldError("images", "INVALID_IMAGES", "images 必须是字符串列表"))
        elif len(value) > settings.max_images:
            errors.append(
                FieldError("images", "TOO_MANY_IMAGES", f"images 最多 {settings.max_images} 张")
            )
        else:
            owned = _allowed_files(db, org_id)
            for file_id in value:
                if file_id not in owned:
                    errors.append(
                        FieldError(
                            "images",
                            "INVALID_IMAGE_FILE",
                            f"images 中的 {file_id} 不是本企业上传的文件 id",
                        )
                    )
                    break

    # expire_days
    if present("expire_days"):
        value = data.get("expire_days")
        if value is None:
            errors.append(FieldError("expire_days", "MISSING_EXPIRE_DAYS", "expire_days 为必填项"))
        elif value not in EXPIRE_DAYS_ALLOWED:
            errors.append(
                FieldError(
                    "expire_days",
                    "INVALID_EXPIRE_DAYS",
                    "expire_days 只能是 30、60、90 之一",
                )
            )

    return errors
