"""AC4：提交成功后审核队列桩收到资源 id，资源状态为 pending_review。"""
from __future__ import annotations

from tests.conftest import HEADERS, make_payload


def test_review_queue_stub_receives_resource_id(client, registered_files):
    registered_files(["file-q-1"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(action="submit"),
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    body = response.json()

    queue = client.app.state.review_queue
    assert body["id"] in queue.received
    assert body["status"] == "pending_review"


def test_draft_does_not_enqueue_to_review_queue(client, registered_files):
    registered_files(["file-q-2"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(action="save_draft"),
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    queue = client.app.state.review_queue
    assert queue.received == []
