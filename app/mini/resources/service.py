"""资源发布与编辑的业务逻辑。

提交时依次检查：
① 标题与描述联系方式检测 -> 422 CONTACT_NOT_ALLOWED（给出命中字段）
② 微信 msgSecCheck          -> 422 CONTENT_RISKY
③ 同一企业每天最多 5 条     -> 429
④ 与本企业 30 天内已发布资源标题相似度 >= 0.9 -> 409 DUPLICATE_SUSPECTED（force=true 可再提交）
"""
from __future__ import annotations

import difflib
from datetime import date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.msgsec import MsgSecClient
from app.models import MiniPrefillLog, MiniResource, MiniResourceSubmitLog
from app.review_queue import ReviewQueue
from app.mini.resources.contact_patterns import detect_contact
from app.mini.resources.validation import validate_resource

# 状态机：draft -> pending_review -> published / rejected / offline
STATUS_DRAFT = "draft"
STATUS_PENDING_REVIEW = "pending_review"
STATUS_PUBLISHED = "published"
STATUS_REJECTED = "rejected"
STATUS_OFFLINE = "offline"

# 编辑 / 提交只允许这些状态
EDITABLE_STATUSES: frozenset[str] = frozenset({STATUS_DRAFT, STATUS_REJECTED, STATUS_OFFLINE})


def _raise_contact(hits: dict[str, set[str]]) -> None:
    raise HTTPException(
        status_code=422,
        detail={
            "code": "CONTACT_NOT_ALLOWED",
            "message": "标题或描述中包含不允许的联系方式",
            "fields": sorted(hits.keys()),
            "categories": {field: sorted(cats) for field, cats in hits.items()},
        },
    )


def _raise_msgsec(fields: list[str]) -> None:
    raise HTTPException(
        status_code=422,
        detail={
            "code": "CONTENT_RISKY",
            "message": "内容未通过安全检测",
            "fields": fields,
        },
    )


def check_contact(title: str | None, description: str | None) -> dict[str, set[str]]:
    hits: dict[str, set[str]] = {}
    for field, text in (("title", title), ("description", description)):
        cats = detect_contact(text)
        if cats:
            hits[field] = cats
    return hits


def run_submission_checks(
    db: Session,
    org_id: str,
    title: str | None,
    description: str | None,
    msgsec_client: MsgSecClient,
    force: bool = False,
) -> None:
    """按序执行提交前的 4 项检查，不通过即抛 HTTPException。"""
    # ① 联系方式检测
    hits = check_contact(title, description)
    if hits:
        _raise_contact(hits)

    # ② msgSecCheck
    risky_fields: list[str] = []
    for field, text in (("title", title), ("description", description)):
        if msgsec_client.check(text or "").risky:
            risky_fields.append(field)
    if risky_fields:
        _raise_msgsec(risky_fields)

    # ③ 每日提交频率限制（存草稿不计入，这里只统计提交日志）
    today = date.today().isoformat()
    submitted = db.scalar(
        select(func.count())
        .select_from(MiniResourceSubmitLog)
        .where(
            MiniResourceSubmitLog.org_id == org_id,
            MiniResourceSubmitLog.submit_date == today,
            MiniResourceSubmitLog.deleted_at.is_(None),
        )
    ) or 0
    if submitted >= settings.max_submit_per_day:
        raise HTTPException(
            status_code=429,
            detail={
                "code": "RATE_LIMITED",
                "message": f"同一企业每天最多提交 {settings.max_submit_per_day} 条资源",
                "submitted_today": submitted,
            },
        )

    # ④ 标题相似度（force=true 时跳过）
    if not force:
        window_start = datetime.utcnow() - timedelta(days=settings.similarity_window_days)
        published = db.scalars(
            select(MiniResource).where(
                MiniResource.org_id == org_id,
                MiniResource.status == STATUS_PUBLISHED,
                MiniResource.deleted_at.is_(None),
                MiniResource.created_at >= window_start,
            )
        ).all()
        for published_resource in published:
            similarity = difflib.SequenceMatcher(None, published_resource.title, title or "").ratio()
            if similarity >= settings.title_similarity_threshold:
                raise HTTPException(
                    status_code=409,
                    detail={
                        "code": "DUPLICATE_SUSPECTED",
                        "message": "标题与近 30 天已发布资源相似度过高",
                        "similar_to": published_resource.id,
                        "similarity": round(similarity, 4),
                    },
                )


def _finalize_submit(
    db: Session,
    resource: MiniResource,
    org_id: str,
    site_id: str,
    actor: str,
    force: bool,
    review_queue: ReviewQueue,
) -> None:
    """提交成功：写提交日志、置为 pending_review、回填预填记录、写入审核队列桩。"""
    today = date.today().isoformat()
    db.add(
        MiniResourceSubmitLog(
            org_id=org_id,
            site_id=site_id,
            created_by=actor,
            resource_id=resource.id,
            submit_date=today,
            force_flag=force,
            title=resource.title,
        )
    )
    resource.status = STATUS_PENDING_REVIEW
    resource.force_submitted = force
    if resource.prefill_log_id:
        prefill = db.scalar(
            select(MiniPrefillLog).where(
                MiniPrefillLog.prefill_log_id == resource.prefill_log_id,
                MiniPrefillLog.org_id == org_id,
                MiniPrefillLog.deleted_at.is_(None),
            )
        )
        if prefill is not None:
            prefill.adopted = True
    review_queue.enqueue(resource.id)


def get_resource(db: Session, enterprise, resource_id: str) -> MiniResource:
    resource = db.scalar(
        select(MiniResource).where(
            MiniResource.id == resource_id,
            MiniResource.org_id == enterprise.org_id,
            MiniResource.deleted_at.is_(None),
        )
    )
    if resource is None:
        raise HTTPException(status_code=404, detail={"code": "RESOURCE_NOT_FOUND", "message": "资源不存在或不属于本企业"})
    return resource


def create_resource(
    db: Session,
    enterprise,
    payload,
    msgsec_client: MsgSecClient,
    review_queue: ReviewQueue,
) -> MiniResource:
    data = payload.model_dump()
    action = data.pop("action", STATUS_DRAFT)
    force = bool(data.pop("force", False))

    errors = validate_resource(db, enterprise.org_id, data, partial=False)
    if errors:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "字段校验未通过",
                "errors": [e.to_dict() for e in errors],
            },
        )

    resource = MiniResource(
        org_id=enterprise.org_id,
        site_id=enterprise.site_id,
        created_by=enterprise.actor,
        type=data["type"],
        category=data["category"],
        title=data["title"],
        description=data["description"],
        industry_tags=data.get("industry_tags") or [],
        images=data.get("images") or [],
        expire_days=data["expire_days"],
        prefill_log_id=data.get("prefill_log_id"),
        status=STATUS_DRAFT,
    )
    db.add(resource)
    db.flush()

    if action == "submit":
        run_submission_checks(
            db, enterprise.org_id, resource.title, resource.description, msgsec_client, force=force
        )
        _finalize_submit(
            db, resource, enterprise.org_id, enterprise.site_id, enterprise.actor, force, review_queue
        )
    db.commit()
    db.refresh(resource)
    return resource


def update_resource(
    db: Session,
    enterprise,
    resource: MiniResource,
    payload,
) -> MiniResource:
    if resource.status not in EDITABLE_STATUSES:
        raise HTTPException(
            status_code=409,
            detail={"code": "RESOURCE_NOT_EDITABLE", "message": "只有 draft / rejected / offline 状态的资源可以编辑", "status": resource.status},
        )
    data = {key: value for key, value in payload.model_dump().items() if value is not None}
    errors = validate_resource(db, enterprise.org_id, data, partial=True)
    if errors:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "字段校验未通过",
                "errors": [e.to_dict() for e in errors],
            },
        )
    for key, value in data.items():
        setattr(resource, key, value)
    db.commit()
    db.refresh(resource)
    return resource


def submit_resource(
    db: Session,
    enterprise,
    resource: MiniResource,
    force: bool,
    msgsec_client: MsgSecClient,
    review_queue: ReviewQueue,
) -> MiniResource:
    if resource.status not in EDITABLE_STATUSES:
        raise HTTPException(
            status_code=409,
            detail={"code": "RESOURCE_NOT_EDITABLE", "message": "只有 draft / rejected / offline 状态的资源可以提交审核", "status": resource.status},
        )
    run_submission_checks(
        db, enterprise.org_id, resource.title, resource.description, msgsec_client, force=force
    )
    _finalize_submit(
        db, resource, enterprise.org_id, enterprise.site_id, enterprise.actor, force, review_queue
    )
    db.commit()
    db.refresh(resource)
    return resource
