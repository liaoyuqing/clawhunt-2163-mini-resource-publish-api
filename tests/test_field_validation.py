"""AC1：6 类字段校验错误全部返回 422 且 detail 给出具体命中字段名。"""
from __future__ import annotations

import pytest

from tests.conftest import HEADERS, make_payload


@pytest.mark.parametrize(
    ("override", "expected_field", "expected_code"),
    [
        ({"type": None}, "type", "MISSING_TYPE"),
        ({"category": "unknown-category"}, "category", "INVALID_CATEGORY"),
        ({"title": "太短"}, "title", "INVALID_TITLE_LENGTH"),
        ({"description": "太短"}, "description", "INVALID_DESCRIPTION_LENGTH"),
        ({"industry_tags": ["不存在的标签"]}, "industry_tags", "INVALID_INDUSTRY_TAGS"),
        ({"expire_days": 45}, "expire_days", "INVALID_EXPIRE_DAYS"),
    ],
    ids=["type-missing", "category-invalid", "title-length", "description-length", "industry-tag", "expire-days"],
)
def test_field_validation_returns_422_with_hit_field(
    client, registered_files, override, expected_field, expected_code
):
    registered_files(["file-0001"])
    response = client.post("/api/mini/resources", json=make_payload(**override), headers=HEADERS)

    assert response.status_code == 422, response.text
    detail = response.json()["detail"]
    assert detail["code"] == "VALIDATION_ERROR"
    errors = detail["errors"]
    assert any(item["field"] == expected_field for item in errors), errors
    assert any(item["field"] == expected_field and item["code"] == expected_code for item in errors), errors


def test_images_must_be_own_uploaded_file(client, registered_files):
    registered_files(["file-0001"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(images=["file-9999"]),
        headers=HEADERS,
    )
    assert response.status_code == 422, response.text
    errors = response.json()["detail"]["errors"]
    assert any(item["field"] == "images" and item["code"] == "INVALID_IMAGE_FILE" for item in errors)
