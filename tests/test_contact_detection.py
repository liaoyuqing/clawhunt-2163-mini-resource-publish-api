"""AC2：联系方式检测对 30 条虚构样例全部判断正确。

样例分 5 类联系方式各 4 条 + 正常文本 10 条，参数化逐条断言。
号码 / 邮箱均为虚构值（.invalid 域名、假号段）。
"""
from __future__ import annotations

import pytest

from app.mini.resources.contact_patterns import detect_contact

# (样例文本, 期望命中类别集合)；正常文本期望空集
CONTACT_SAMPLES: list[tuple[str, set[str]]] = [
    # 手机号 x4
    ("联系我 13800000000 获取详情", {"mobile"}),
    ("手机号 13912345678 可以联系", {"mobile"}),
    ("请拨 15012345678 与客服沟通", {"mobile"}),
    ("客服电话 18698765432 已接通", {"mobile"}),
    # 座机 x4
    ("座机 010-87654321 欢迎来电", {"landline"}),
    ("办公电话 02187654321 转前台", {"landline"}),
    ("电话：0755-87654321 值班室", {"landline"}),
    ("总机 010 87654321 可留言", {"landline"}),
    # 邮箱 x4
    ("邮箱 contact@example.invalid 可留言", {"email"}),
    ("发邮件到 demo.user@example.invalid", {"email"}),
    ("联系邮箱 abc@test.invalid 谢谢", {"email"}),
    ("邮件: x.y@demo.invalid 接收", {"email"}),
    # 微信号 x4
    ("微信号：demo_wx01 欢迎添加", {"wechat"}),
    ("微信 demo_wx02 联系本人", {"wechat"}),
    ("wechat: demo_wx03 详聊", {"wechat"}),
    ("加 wx 号 demo_wx04 咨询", {"wechat"}),
    # QQ 号 x4
    ("QQ 1234567890 可联系", {"qq"}),
    ("qq号：987654321 在线", {"qq"}),
    ("QQ号 5555666677 找我", {"qq"}),
    ("加我QQ：1111222233 详谈", {"qq"}),
    # 正常文本 x10（无任何联系方式）
    ("本资源介绍会员空间的使用方法，请按步骤操作。", set()),
    ("这是一段正常的资源描述，介绍课程的大致内容。", set()),
    ("欢迎查阅资源详情，了解更多会员权益信息。", set()),
    ("资源内容涵盖基础概念与进阶操作说明，供参考。", set()),
    ("请根据实际需求选择适合的会员资源与服务。", set()),
    ("本说明用于演示资源发布流程，不含联系信息。", set()),
    ("会员可在此查看资源列表并了解具体使用规则。", set()),
    ("该资源面向新成员，介绍平台的基本功能与入口。", set()),
    ("资源详情页展示课程大纲与学习安排，便于规划。", set()),
    ("本文档描述资源编辑与提交审核的一般流程。", set()),
]


@pytest.mark.parametrize(
    ("text", "expected"),
    CONTACT_SAMPLES,
    ids=[f"sample-{i:02d}" for i in range(len(CONTACT_SAMPLES))],
)
def test_contact_detection_sample(text, expected):
    assert detect_contact(text) == expected


def test_contact_detection_sample_table_is_complete():
    """样例表必须覆盖 5 类联系方式各 4 条 + 正常文本 10 条，共 30 条。"""
    categories = {cat for _, cats in CONTACT_SAMPLES for cat in cats}
    assert categories == {"mobile", "landline", "email", "wechat", "qq"}
    per_category = {
        cat: sum(1 for _, cats in CONTACT_SAMPLES if cats == {cat}) for cat in categories
    }
    assert per_category == {"mobile": 4, "landline": 4, "email": 4, "wechat": 4, "qq": 4}
    normal = sum(1 for _, cats in CONTACT_SAMPLES if not cats)
    assert normal == 10
    assert len(CONTACT_SAMPLES) == 30



def test_contact_in_description_blocked_by_api(client, registered_files):
    """接口层：描述命中联系方式返回 422 CONTACT_NOT_ALLOWED 并给出命中字段。"""
    from tests.conftest import HEADERS, make_payload

    registered_files(["file-0001"])
    response = client.post(
        "/api/mini/resources",
        json=make_payload(action="submit", description="联系我 13800000000 获取详情"),
        headers=HEADERS,
    )
    assert response.status_code == 422, response.text
    detail = response.json()["detail"]
    assert detail["code"] == "CONTACT_NOT_ALLOWED"
    assert "description" in detail["fields"]
    assert "mobile" in detail["categories"]["description"]