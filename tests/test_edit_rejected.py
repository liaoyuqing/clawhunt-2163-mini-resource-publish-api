"""AC1：编辑驳回（rejected）资源。"""
from __future__ import annotations

from tests.conftest import HEADERS, make_payload


def _create_draft(client, registered_files) -> dict:
    registered_files(["file-0001", "file-0002"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(action="save_draft"),
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_edit_rejected_resource_succeeds(client, registered_files):
    resource = _create_draft(client, registered_files)

    # 模拟员工审核驳回
    response = client.put(
        f"/api/mini/resources/{resource['id']}",
        json={"status": None},
        headers=HEADERS,
    )
    assert response.status_code == 200

    # 将状态改为 rejected 后编辑
    from app.db import SessionLocal
    from app.models import MiniResource

    session = SessionLocal()
    row = session.get(MiniResource, resource["id"])
    row.status = "rejected"
    session.commit()
    session.close()

    response = client.put(
        f"/api/mini/resources/{resource['id']}",
        json=make_payload(title="会员空间资源发布接口修订后标题", description="修订后的虚构描述文本，用于编辑驳回资源的测试验证。"),
        headers=HEADERS,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "rejected"
    assert body["title"] == "会员空间资源发布接口修订后标题"


def test_edit_pending_review_resource_returns_409(client, registered_files):
    resource = _create_draft(client, registered_files)
    response = client.post(
        f"/api/mini/resources/{resource['id']}/submit",
        headers=HEADERS,
    )
    assert response.status_code == 200, response.text

    response = client.put(
        f"/api/mini/resources/{resource['id']}",
        json=make_payload(),
        headers=HEADERS,
    )
    assert response.status_code == 409, response.text
    assert response.json()["detail"]["code"] == "RESOURCE_NOT_EDITABLE"
