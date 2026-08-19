# -*- coding: utf-8 -*-
"""core.growth.collectors.tracker —— 建议结果追踪器（骨架层）。"""
import time
import uuid
from typing import List, Dict, Optional
from core.growth.collectors.base import BaseCollector
from core.growth.schema import GrowthEvent


class ResultTracker(BaseCollector):
    """建议结果追踪器。追踪用户是否执行了 Agent 给出的建议。

    检测规则（正负关键词、等待窗口）由灵魂配置提供。
    """

    def __init__(self, queue, detection_config: dict = None):
        super().__init__(queue)
        self.pending: List[Dict] = []
        self.positive_keywords = detection_config.get("positive_keywords", []) if detection_config else []
        self.negative_keywords = detection_config.get("negative_keywords", []) if detection_config else []
        self.min_wait_sec = detection_config.get("min_wait_sec", 1800)
        self.max_wait_sec = detection_config.get("max_wait_sec", 7200)

    def register_advice(self, advice_text: str, advice_type: str, conv_id: str) -> str:
        """注册一条待追踪的建议，返回 tracker_id。"""
        tracker_id = str(uuid.uuid4())[:8]
        tracker = {
            "tracker_id": tracker_id,
            "advice_text": advice_text,
            "advice_type": advice_type,
            "conv_id": conv_id,
            "timestamp": time.time(),
            "status": "pending",
        }
        self.pending.append(tracker)
        event = GrowthEvent(
            source="agent",
            event_type="advice_given",
            content_raw=f"Advice given: {advice_text}",
            entities=[advice_type],
            context={"tracker_id": tracker_id, "advice_type": advice_type},
        )
        self.queue.append(event)
        return f"tracker_{tracker_id}"

    def check_response(self, user_message: str, conv_id: str) -> Optional[Dict]:
        """检查用户消息是否为某条建议的结果。

        只匹配同一会话（conv_id）的建议，且须在等待窗口 [min_wait, max_wait] 内。
        """
        now = time.time()
        valid = [
            t for t in self.pending
            if t["conv_id"] == conv_id  # 只结算同会话的建议（避免跨会话误判）
            and self.min_wait_sec <= now - t["timestamp"] <= self.max_wait_sec
            and t["status"] == "pending"
        ]
        if not valid:
            return None
        lowered = user_message.lower()
        has_result = any(kw.lower() in lowered
                         for kw in self.positive_keywords + self.negative_keywords)
        if not has_result:
            return None
        tracker = valid[-1]
        tracker["status"] = "resolved"
        is_positive = any(kw.lower() in lowered for kw in self.positive_keywords) and \
            not any(kw.lower() in lowered for kw in self.negative_keywords)
        sentiment = 2 if is_positive else -1
        event = GrowthEvent(
            source="user",
            event_type="advice_tracked",
            content_raw=f"Advice tracked: {tracker['advice_text']} | Result: {user_message}",
            entities=[tracker["advice_type"], "advice_tracking"],
            emotional_valence=sentiment,
            context={
                "tracker_id": tracker["tracker_id"],
                "advice_type": tracker["advice_type"],
                "result": user_message,
                "is_positive": is_positive,
            },
        )
        self.queue.append(event)
        return {
            "tracker_id": tracker["tracker_id"],
            "is_positive": is_positive,
            "result": user_message,
        }

    def cleanup(self) -> int:
        """清除超过最大等待窗口的建议，返回清除数量。"""
        now = time.time()
        before = len(self.pending)
        self.pending = [t for t in self.pending if now - t["timestamp"] <= self.max_wait_sec]
        return before - len(self.pending)
