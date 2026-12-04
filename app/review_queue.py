"""资源审核队列的桩服务接口。

提交成功后资源对接模块会把资源 id 写入审核队列；
本工程使用桩实现，便于离线测试断言「桩收到了资源 id」。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class ReviewQueueStub:
    """审核队列桩：记录收到的资源 id。"""

    received: list[str] = field(default_factory=list)

    def enqueue(self, resource_id: str) -> None:
        self.received.append(resource_id)


class ReviewQueue(Protocol):
    def enqueue(self, resource_id: str) -> None: ...
