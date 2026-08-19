# -*- coding: utf-8 -*-
"""core.growth.collectors.signal_detector —— 通用信号检测器（配置驱动）。

支持：
- 否定词过滤：命中否定词（如「不」「没」）时跳过该信号，避免「我不累」误报
- 长词优先：关键词按长度降序匹配，避免短词吞长词（「太累」优先于「累」）
- 大小写配置：case_sensitive 默认 False
- 冷却按 topic 独立（一个 topic 触发不影响其他 topic）
"""
from typing import Optional, Dict, Any, List
import time


class SignalDetector:
    """通用信号检测器。接收配置字典，检测文本是否命中信号。

    配置格式由灵魂层提供，骨架层不硬编码任何业务语义。
    """

    def __init__(self, config: Dict[str, Any]):
        self.keywords: List[str] = sorted(config.get("keywords", []), key=len, reverse=True)
        self.negations: List[str] = sorted(config.get("negations", []), key=len, reverse=True)
        self.max_per_topic = config.get("max_per_topic", 1)
        self.min_interval_sec = config.get("min_interval_sec", 1800)
        self.templates = config.get("templates", {})
        self.case_sensitive = config.get("case_sensitive", False)
        self._signal_type = config.get("signal_type", "generic")
        self._topic_count: Dict[str, int] = {}
        self._last_trigger_time: Dict[str, float] = {}

    def detect(self, text: str, topic: str = "default") -> Optional[Dict[str, Any]]:
        """检测文本是否包含信号关键词。

        返回: {matched_keyword, template, topic, detector_type} 或 None
        """
        if not text:
            return None
        haystack = text if self.case_sensitive else text.lower()

        matched_kw = self._find_keyword(haystack)
        if not matched_kw:
            return None
        if self._topic_count.get(topic, 0) >= self.max_per_topic:
            return None
        now = time.time()
        last = self._last_trigger_time.get(topic, 0.0)
        if now - last < self.min_interval_sec:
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

    def _find_keyword(self, haystack: str) -> Optional[str]:
        """长词优先，返回第一个「命中且未被否定」的关键词。"""
        for kw in self.keywords:
            nkw = kw if self.case_sensitive else kw.lower()
            idx = haystack.find(nkw)
            if idx < 0:
                continue
            if self._is_negated_at(haystack, idx):
                continue
            return kw
        return None

    def _is_negated_at(self, haystack: str, idx: int) -> bool:
        """检查关键词位置前 2 个字符内是否紧邻否定词。"""
        if not self.negations:
            return False
        prefix = haystack[max(0, idx - 2):idx]
        for neg in self.negations:
            nneg = neg if self.case_sensitive else neg.lower()
            if nneg in prefix:
                return True
        return False
