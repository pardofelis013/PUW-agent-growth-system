# -*- coding: utf-8 -*-
"""core.growth.collectors.feedback —— 反馈/纠正 + 指令采集器（骨架层）。"""
from typing import Optional, Tuple, List
from core.growth.collectors.base import BaseCollector
from core.growth.schema import GrowthEvent


class FeedbackCollector(BaseCollector):
    """反馈采集器。从配置加载纠正规则和指令前缀，检测反馈并写入队列。"""

    def __init__(self, queue, correction_config: dict = None, command_config: dict = None):
        super().__init__(queue)
        self.correction_keywords = correction_config.get("keywords", []) if correction_config else []
        self.correction_classifier = correction_config.get("classifier_map", {}) if correction_config else {}
        self.command_prefixes = command_config.get("prefixes", {}) if command_config else {}
        # 长前缀优先：避免短前缀吞长前缀（如 "# 记" 吞 "# 记住"）
        self._ordered_prefixes: List[tuple] = sorted(
            self.command_prefixes.items(), key=lambda kv: len(kv[1]), reverse=True
        )
        self._last_agent_response = ""

    def set_last_agent_response(self, response: str):
        self._last_agent_response = response

    def collect_correction(self, user_message: str, turn_id: str = "") -> Optional[GrowthEvent]:
        if not user_message or not user_message.strip():
            return None
        is_correction = any(kw in user_message for kw in self.correction_keywords)
        if not is_correction:
            return None
        corr_type = self._classify(user_message)
        event = GrowthEvent(
            source="user",
            event_type="feedback",
            content_raw=f"Correction: {user_message}",
            entities=["personality_correction", corr_type],
            emotional_valence=-2,
            context={
                "correction_text": user_message,
                "referenced_turn": turn_id,
                "agent_original_response": self._last_agent_response,
                "correction_type": corr_type,
            },
            heat=2.0,
        )
        self.queue.append(event)
        return event

    def collect_command(self, user_message: str) -> Optional[Tuple[str, dict]]:
        """检测指令前缀。返回 (action, params) 或 None。不直接执行，只检测。"""
        if not user_message or not user_message.strip():
            return None
        msg = user_message.strip()
        for action, prefix in self._ordered_prefixes:
            if msg.startswith(prefix):
                content = msg[len(prefix):].strip()
                return (action, {"content": content, "raw": msg})
        return None

    def _classify(self, text: str) -> str:
        for keyword, ctype in self.correction_classifier.items():
            if keyword in text:
                return ctype
        return "general_correction"
