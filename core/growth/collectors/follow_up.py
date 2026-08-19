# -*- coding: utf-8 -*-
"""core.growth.collectors.follow_up —— 追问信号采集器（骨架层）。"""
from typing import Optional, Dict, Any
from core.growth.collectors.base import BaseCollector
from core.growth.collectors.signal_detector import SignalDetector
from core.growth.schema import GrowthEvent


class FollowUpCollector(BaseCollector):
    """追问信号采集器（骨架层）。

    职责：检测用户消息中的信号 → 生成 signal_detected 事件入队 → 返回检测结果。
    不拼接回复文本，回复渲染由注入管线（inject.py）负责。
    """

    def __init__(self, queue, detector_config: Dict[str, Any]):
        super().__init__(queue)
        self.detector = SignalDetector(detector_config)

    def collect(self, user_message: str, topic: str = "default") -> Optional[Dict[str, Any]]:
        result = self.detector.detect(user_message, topic)
        if not result:
            return None
        event = GrowthEvent(
            source="user",
            event_type="signal_detected",
            content_raw=f"Signal detected: {result['matched_keyword']} in topic '{topic}'",
            entities=[result["matched_keyword"], result["detector_type"]],
            context={
                "matched_keyword": result["matched_keyword"],
                "template": result["template"],
                "topic": topic,
                "detector_type": result["detector_type"],
                "original_message": user_message,
            },
            heat=1.5,
        )
        self.queue.append(event)
        return result
