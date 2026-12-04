"""msgSecCheck 桩：命中返回 422 CONTENT_RISKY，不命中正常通过。"""
from __future__ import annotations

from tests.conftest import HEADERS, make_payload
from app.msgsec import RiskyMsgSecClient, StubMsgSecClient


def test_msgsec_hit_returns_422_content_risky(client, registered_files):
    registered_files(["file-m-1"])
    client.app.state.msgsec_client = RiskyMsgSecClient()
    response = client.post(
        "/api/mini/resources",
        json=make_payload(action="submit"),
        headers=HEADERS,
    )
    assert response.status_code == 422, response.text
    detail = response.json()["detail"]
    assert detail["code"] == "CONTENT_RISKY"
    assert "title" in detail["fields"]


def test_msgsec_no_hit_passes(client, registered_files):
    registered_files(["file-m-2"])
    client.app.state.msgsec_client = StubMsgSecClient()
    response = client.post(
        "/api/mini/resources",
        json=make_payload(action="submit"),
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "pending_review"
