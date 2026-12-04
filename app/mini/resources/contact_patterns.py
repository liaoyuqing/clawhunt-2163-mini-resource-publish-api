"""联系方式模式检测。

覆盖 5 类模式：手机号 / 座机 / 邮箱 / 微信号 / QQ 号。
所有样例号码、邮箱均为虚构值。
"""
from __future__ import annotations

import re

MOBILE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
LANDLINE = re.compile(r"(?<![0-9])0\d{2,3}[-\s]?\d{7,8}(?![0-9])")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
WECHAT = re.compile(
    r"(?<![A-Za-z])(?:微信号|微信|wechat|wx)\s*(?:号)?\s*[:：=]?\s*([A-Za-z0-9_-]{5,20})(?![A-Za-z0-9_-])"
)
QQ = re.compile(
    r"(?<![0-9A-Za-z])(?:QQ号|QQ|qq)\s*(?:号)?\s*[:：=]?\s*([0-9]{5,11})(?![0-9])"
)

PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("mobile", MOBILE),
    ("landline", LANDLINE),
    ("email", EMAIL),
    ("wechat", WECHAT),
    ("qq", QQ),
)


def detect_contact(text: str | None) -> set[str]:
    """返回文本中命中的联系方式类别集合（可能为空集）。"""
    if not text:
        return set()
    hits: set[str] = set()
    for category, pattern in PATTERNS:
        if pattern.search(text):
            hits.add(category)
    return hits
