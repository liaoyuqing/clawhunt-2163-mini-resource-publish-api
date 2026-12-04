"""跨企业隔离：换个 org_id 也拿不到别家的资源与文件。

这是「多租户接口不能只靠调用方自觉传对 org」的反向对照：
所有资源查询都按 org_id 过滤，越权统一 404，不泄露资源是否存在。
"""
from __future__ import annotations

from tests.conftest import HEADERS, ORG_ID, SITE_ID, make_payload

OTHER_ORG_HEADERS = {
    "X-Org-Id": "org-fictional-9999",
    "X-Site-Id": "site-fictional-9999",
    "X-Actor": "actor-fictional-9999",
}


def _create_draft(client, registered_files) -> dict:
    registered_files(["file-0001"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(action="save_draft"),
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_other_org_cannot_edit_resource(client, registered_files):
    resource = _create_draft(client, registered_files)
    response = client.put(
        f"/api/mini/resources/{resource['id']}",
        json=make_payload(title="别家企业尝试改写他人资源标题"),
        headers=OTHER_ORG_HEADERS,
    )
    assert response.status_code == 404, response.text
    assert response.json()["detail"]["code"] == "RESOURCE_NOT_FOUND"


def test_other_org_cannot_submit_resource(client, registered_files):
    resource = _create_draft(client, registered_files)
    response = client.post(
        f"/api/mini/resources/{resource['id']}/submit",
        headers=OTHER_ORG_HEADERS,
    )
    assert response.status_code == 404, response.text


def test_images_owned_by_another_org_are_rejected(client, registered_files, db):
    """文件 id 真实存在但属于别家企业时，仍按「不是本人上传」拒绝。"""
    from app.models import MiniResourceFile

    db.add(
        MiniResourceFile(
            org_id=OTHER_ORG_HEADERS["X-Org-Id"],
            site_id=OTHER_ORG_HEADERS["X-Site-Id"],
            created_by=OTHER_ORG_HEADERS["X-Actor"],
            file_id="file-foreign-1",
        )
    )
    db.commit()

    response = client.post(
        "/api/mini/resources",
        json=make_payload(images=["file-foreign-1"]),
        headers=HEADERS,
    )
    assert response.status_code == 422, response.text
    errors = response.json()["detail"]["errors"]
    assert any(item["field"] == "images" and item["code"] == "INVALID_IMAGE_FILE" for item in errors)


def test_original_org_still_reads_own_resource(client, registered_files):
    """对照：原企业编辑自己的资源仍然正常，隔离没把正常路径一起挡掉。"""
    resource = _create_draft(client, registered_files)
    response = client.put(
        f"/api/mini/resources/{resource['id']}",
        json=make_payload(title="本企业正常修订资源标题用例"),
        headers=HEADERS,
    )
    assert response.status_code == 200, response.text
    assert response.json()["org_id"] == ORG_ID
