"""会员端资源发布与编辑接口路由。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import EnterpriseContext, get_current_enterprise
from app.schemas import ResourceCreate, ResourceOut, ResourceUpdate
from app.mini.resources import service

router = APIRouter(prefix="/api/mini/resources", tags=["mini-resources"])


@router.post("", response_model=ResourceOut, status_code=201)
def create_resource(
    payload: ResourceCreate,
    request: Request,
    enterprise: EnterpriseContext = Depends(get_current_enterprise),
    db: Session = Depends(get_db),
) -> ResourceOut:
    """POST /api/mini/resources：action=save_draft 存草稿，action=submit 直接提交。"""
    resource = service.create_resource(
        db, enterprise, payload, request.app.state.msgsec_client, request.app.state.review_queue
    )
    return ResourceOut.model_validate(resource)


@router.put("/{resource_id}", response_model=ResourceOut)
def update_resource(
    resource_id: str,
    payload: ResourceUpdate,
    enterprise: EnterpriseContext = Depends(get_current_enterprise),
    db: Session = Depends(get_db),
) -> ResourceOut:
    """PUT /api/mini/resources/{id}：编辑本企业 draft / rejected / offline 资源。"""
    resource = service.get_resource(db, enterprise, resource_id)
    resource = service.update_resource(db, enterprise, resource, payload)
    return ResourceOut.model_validate(resource)


@router.post("/{resource_id}/submit", response_model=ResourceOut)
def submit_resource(
    resource_id: str,
    request: Request,
    force: bool = Query(default=False, description="标题相似度命中时是否强制提交"),
    enterprise: EnterpriseContext = Depends(get_current_enterprise),
    db: Session = Depends(get_db),
) -> ResourceOut:
    """POST /api/mini/resources/{id}/submit：提交审核。"""
    resource = service.get_resource(db, enterprise, resource_id)
    resource = service.submit_resource(
        db, enterprise, resource, force, request.app.state.msgsec_client, request.app.state.review_queue
    )
    return ResourceOut.model_validate(resource)
