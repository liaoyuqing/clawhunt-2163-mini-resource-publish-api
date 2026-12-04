"""pytest 公共夹具。

关键做法：
- 在导入 app 之前把 DATABASE_URL 指向临时 SQLite，保证零外部依赖、可离线复跑；
- 认证使用固定虚构企业（X-Org-Id / X-Site-Id / X-Actor 头注入），不写真实租户；
- 提供注册「本人上传文件」的助手，用于 images 校验。
"""
from __future__ import annotations

import os
import tempfile

_TMP_DIR = tempfile.mkdtemp(prefix="mini2163-")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DIR}/test.db"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import MiniResourceFile  # noqa: E402

ORG_ID = "org-fictional-0001"
SITE_ID = "site-fictional-0001"
ACTOR = "actor-fictional-0001"

HEADERS = {"X-Org-Id": ORG_ID, "X-Site-Id": SITE_ID, "X-Actor": ACTOR}

# 标准合法载荷（虚构数据，不含任何真实个人信息）
VALID_PAYLOAD: dict = {
    "type": "article",
    "category": "course",
    "title": "会员空间资源发布与编辑接口验证用例",
    "description": "这是一段用于会员空间资源发布接口测试的虚构描述文本，长度满足要求。",
    "industry_tags": ["教育"],
    "images": ["file-0001"],
    "expire_days": 30,
}


def auth_headers() -> dict:
    return dict(HEADERS)


@pytest.fixture()
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def app():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return create_app(seed=True)


DEFAULT_FILE_ID = "file-0001"


@pytest.fixture(autouse=True)
def _register_default_file(client):
    """每个用例都预置 VALID_PAYLOAD.images 里引用的默认文件，避免夹具与载荷错位。"""
    session = SessionLocal()
    try:
        session.add(
            MiniResourceFile(org_id=ORG_ID, site_id=SITE_ID, created_by=ACTOR, file_id=DEFAULT_FILE_ID)
        )
        session.commit()
    finally:
        session.close()
    yield


@pytest.fixture()
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def registered_files(db):
    """注册若干本企业上传文件，返回注册的文件 id 列表。"""

    def _register(file_ids: list[str]) -> list[str]:
        for file_id in file_ids:
            db.add(
                MiniResourceFile(
                    org_id=ORG_ID,
                    site_id=SITE_ID,
                    created_by=ACTOR,
                    file_id=file_id,
                )
            )
        db.commit()
        return file_ids

    return _register


def make_payload(**overrides) -> dict:
    payload = dict(VALID_PAYLOAD)
    payload.update(overrides)
    return payload