"""AC1：同一企业单日第 6 条提交返回 429；存草稿不计入提交次数。"""
from __future__ import annotations

from tests.conftest import HEADERS, make_payload


def _submit_one(client, registered_files, index: int) -> dict:
    registered_files([f"file-{index:04d}"])
    payload = make_payload(
        action="submit",
        title=f"会员空间资源发布接口第 {index} 条测试资源标题",
        images=[f"file-{index:04d}"],
        description=f"这是第 {index} 条用于频率限制测试的虚构描述文本，长度满足要求。",
    )
    response = client.post("/api/mini/resources", json=payload, headers=HEADERS)
    assert response.status_code == 201, response.text
    return response.json()


def test_sixth_submit_returns_429(client, registered_files):
    for index in range(1, 6):
        _submit_one(client, registered_files, index)

    registered_files(["file-0006"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(
            action="submit",
            title="会员空间资源发布接口第六条超限测试资源标题",
            images=["file-0006"],
            description="这是第六条用于频率限制测试的虚构描述文本，应当被限流拦截。",
        ),
        headers=HEADERS,
    )
    assert response.status_code == 429, response.text
    detail = response.json()["detail"]
    assert detail["code"] == "RATE_LIMITED"
    assert detail["submitted_today"] == 5


def test_drafts_do_not_count_toward_submit_quota(client, registered_files, db):
    from sqlalchemy import select

    from app.models import MiniResourceSubmitLog

    for index in range(1, 6):
        registered_files([f"draft-file-{index:04d}"])
        response = client.post(
            "/api/mini/resources",
            json=make_payload(
                action="save_draft",
                title=f"会员空间资源发布接口草稿第 {index} 条标题",
                images=[f"draft-file-{index:04d}"],
            ),
            headers=HEADERS,
        )
        assert response.status_code == 201, response.text

    # 草稿不占额度：仍可正常提交一条
    registered_files(["file-submit-1"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(
            action="submit",
            title="会员空间资源发布接口草稿不计入额度测试标题",
            images=["file-submit-1"],
            description="这是用于验证草稿不计入提交次数的虚构描述文本，长度满足要求。",
        ),
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "pending_review"