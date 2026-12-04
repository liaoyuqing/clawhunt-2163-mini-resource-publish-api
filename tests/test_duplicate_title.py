"""AC3：相似标题提交返回 409，带 force=true 后提交成功。"""
from __future__ import annotations

from tests.conftest import HEADERS, make_payload

DUPLICATE_TITLE = "会员空间资源发布接口相似标题判定用例"


def _seed_published_resource(client, registered_files, title: str, index: int) -> None:
    registered_files([f"pub-file-{index:04d}"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(
            action="submit",
            title=title,
            images=[f"pub-file-{index:04d}"],
            description=f"这是用于相似标题判定的虚构已发布描述文本，长度满足要求，编号 {index}。",
        ),
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    resource_id = response.json()["id"]

    # 模拟审核通过并上架
    from app.db import SessionLocal
    from app.models import MiniResource

    session = SessionLocal()
    row = session.get(MiniResource, resource_id)
    row.status = "published"
    session.commit()
    session.close()


def test_similar_title_returns_409_then_force_succeeds(client, registered_files, db):
    from app.models import MiniResourceSubmitLog
    from sqlalchemy import select

    _seed_published_resource(client, registered_files, DUPLICATE_TITLE, 1)
    registered_files(["file-dup-1"])

    response = client.post(
        "/api/mini/resources",
        json=make_payload(
            action="submit",
            title=DUPLICATE_TITLE,
            images=["file-dup-1"],
            description="这是与已发布资源高度相似的标题用例，用于验证重复标题拦截逻辑。",
        ),
        headers=HEADERS,
    )
    assert response.status_code == 409, response.text
    detail = response.json()["detail"]
    assert detail["code"] == "DUPLICATE_SUSPECTED"
    assert detail["similarity"] >= 0.9

    # force=true 后提交成功
    registered_files(["file-force-1"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(
            action="submit",
            force=True,
            title=DUPLICATE_TITLE,
            images=["file-force-1"],
            description="这是带强制提交标记的相似标题用例，用于验证 force 提交成功并记录标记。",
        ),
        headers=HEADERS,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "pending_review"
    assert body["force_submitted"] is True

    logs = db.scalars(
        select(MiniResourceSubmitLog).where(MiniResourceSubmitLog.resource_id == body["id"])
    ).all()
    assert len(logs) == 1
    assert logs[0].force_flag is True