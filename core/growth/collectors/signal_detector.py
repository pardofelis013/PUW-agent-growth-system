# -*- coding: utf-8 -*-
"""core.growth.collectors.signal_detector —— 通用信号检测器（配置驱动）。"""
from typing import Optional, Dict, Any
import time


class SignalDetector:
    """通用信号检测器。接收配置字典，检测文本是否命中信号。

    配置格式由灵魂层提供，骨架层不硬编码任何业务语义。
    """

    def __init__(self, config: Dict[str, Any]):
        self.keywords = config.get("keywords", [])
        self.max_per_topic = config.get("max_per_topic", 1)
        self.min_interval_sec = config.get("min_interval_sec", 1800)
        self.templates = config.get("templates", {})
        self._signal_type = config.get("signal_type", "generic")
        self._topic_count: Dict[str, int] = {}
        # 冷却时间按 topic 分开记录（修复：原来是全局单值，一个 topic 触发会锁死其他所有 topic）
        self._last_trigger_time: Dict[str, float] = {}

    def detect(self, text: str, topic: str = "default") -> Optional[Dict[str, Any]]:
        """检测文本是否包含信号关键词。

        返回: {matched_keyword, template, topic, detector_type} 或 None
        """
        has_trigger = any(kw in text for kw in self.keywords)
        if not has_trigger:
            return None
        if self._topic_count.get(topic, 0) >= self.max_per_topic:
            return None
        now = time.time()
        last = self._last_trigger_time.get(topic, 0.0)
        if now - last < self.min_interval_sec:
            return None
        matched_kw = next((kw for kw in self.keywords if kw in text), None)
        if not matched_kw:
            return None
        self._topic_count[topic] = self._topic_count.get(topic, 0) + 1
        self._last_trigger_time[topic] = now
        return {
            "matched_keyword": matched_kw,
            "template": self.templates.get(matched_kw, ""),
            "topic": topic,
            "detector_type": self._signal_type,
        }

    def reset_topic(self, topic: str):
        if topic in self._topic_count:
            del self._topic_count[topic]
        if topic in self._last_trigger_time:
            del self._last_trigger_time[topic]
