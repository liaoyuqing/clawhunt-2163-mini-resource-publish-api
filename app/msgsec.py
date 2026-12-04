"""微信 msgSecCheck 的可注入桩客户端。

真实环境替换为对接微信内容安全服务的客户端；本工程默认使用安全桩，
测试可注入命中桩验证 422 CONTENT_RISKY。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Protocol


@dataclass(frozen=True)
class RiskCheckResult:
    risky: bool
    reason: str | None = None


class MsgSecClient(Protocol):
    def check(self, text: str) -> RiskCheckResult: ...


class StubMsgSecClient:
    """默认桩：只有命中给定文本集合时才判定为风险内容。"""

    def __init__(self, risky_texts: Iterable[str] | None = None) -> None:
        self._risky_texts = set(risky_texts or [])

    def check(self, text: str) -> RiskCheckResult:
        if text and text in self._risky_texts:
            return RiskCheckResult(risky=True, reason="stub-msgsec-hit")
        return RiskCheckResult(risky=False)


class RiskyMsgSecClient:
    """测试用：对所有文本一律判定为风险内容。"""

    def check(self, text: str) -> RiskCheckResult:
        return RiskCheckResult(risky=True, reason="stub-msgsec-risky")
