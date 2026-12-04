"""AC1：存草稿、直接提交。"""
from __future__ import annotations

from tests.conftest import HEADERS, make_payload


def test_save_draft_creates_draft_resource(client, registered_files, db):
    registered_files(["file-0001"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(action="save_draft"),
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "draft"
    assert body["org_id"] == HEADERS["X-Org-Id"]

    # 存草稿不计入提交次数
    from app.models import MiniResourceSubmitLog
    from sqlalchemy import select

    submitted = db.scalars(
        select(MiniResourceSubmitLog).where(MiniResourceSubmitLog.resource_id == body["id"])
    ).all()
    assert submitted == []


def test_direct_submit_creates_pending_review(client, registered_files, db):
    registered_files(["file-0001"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(action="submit"),
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "pending_review"

    from app.models import MiniResourceSubmitLog
    from sqlalchemy import select

    logs = db.scalars(
        select(MiniResourceSubmitLog).where(MiniResourceSubmitLog.resource_id == body["id"])
    ).all()
    assert len(logs) == 1
    assert logs[0].force_flag is False


def test_missing_auth_headers_returns_401(client, registered_files):
    registered_files(["file-0001"])
    response = client.post("/api/mini/resources", json=make_payload())
    assert response.status_code == 401, response.text
