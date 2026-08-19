# -*- coding: utf-8 -*-
"""core.growth.bridge —— 生长桥接编排器（骨架层）。

将采集器 + 注入管线编排成「采集 → 事件 → 注入」的完整流程。
零业务语义：所有组件（collector / injector / belief_store）由外部注入，
本模块只负责编排，不加载任何灵魂配置。
"""
import time
from typing import Dict, Any


class GrowthBridge:
    """生长桥接器。编排采集与注入流程。组件由外部注入。"""

    def __init__(self, queue, env_collector, follow_up_collector, feedback_collector,
                 tracker, belief_store=None, injector=None):
        self.queue = queue
        self.env = env_collector
        self.follow_up = follow_up_collector
        self.feedback = feedback_collector
        self.tracker = tracker
        self.belief_store = belief_store
        self.injector = injector
        self.session_start_time = None
        self.last_response_latency = 0.0
        self._last_pre: Dict[str, Any] = {}

    def on_session_start(self):
        self.session_start_time = time.time()

    def before_response(self, user_message: str, topic: str = "default") -> Dict[str, Any]:
        """回复前采集：信号/反馈/指令/追踪。结果暂存供 after_response 使用。"""
        results = {
            "follow_up": self.follow_up.collect(user_message, topic),
            "feedback": self.feedback.collect_correction(user_message),
            "command": self.feedback.collect_command(user_message),
            "tracker": self.tracker.check_response(user_message, conv_id="default"),
        }
        self._last_pre = results
        return results

    def after_response(self, response_text: str, user_message: str, topic: str = "default") -> str:
        """回复后：环境采集 + 注入管线（追问/追踪/信念影响）。返回最终回复。"""
        session_duration = 0.0
        if self.session_start_time:
            session_duration = (time.time() - self.session_start_time) / 60
        self.env.collect(session_duration_min=session_duration,
                         response_latency_sec=self.last_response_latency)
        self.feedback.set_last_agent_response(response_text)

        modified = response_text
        pre = self._last_pre or {}
        if self.injector:
            if pre.get("follow_up"):
                modified = self.injector.inject_follow_up(modified, pre["follow_up"])
            if pre.get("tracker"):
                modified = self.injector.inject_tracker_note(modified, pre["tracker"])
            context = self._build_context(user_message, topic, pre)
            modified = self.injector.inject_belief_influence(modified, context)
        return modified

    def _build_context(self, user_message: str, topic: str, pre: Dict[str, Any]) -> Dict[str, Any]:
        """构建信念检索上下文。MVP：以当前时段为主，话题线索为辅。"""
        hour = time.localtime().tm_hour
        if 5 <= hour < 12:
            time_of_day = "morning"
        elif 12 <= hour < 18:
            time_of_day = "afternoon"
        elif 18 <= hour < 23:
            time_of_day = "evening"
        else:
            time_of_day = "night"
        topics = []
        if pre.get("follow_up"):
            topics.append(pre["follow_up"].get("matched_keyword", topic))
        else:
            topics.append(topic)
        return {"topics": topics, "entities": [], "time_of_day": time_of_day}

    def on_advice_given(self, advice_text: str, advice_type: str, conv_id: str = "default"):
        self.tracker.register_advice(advice_text, advice_type, conv_id)

    def get_queue_stats(self) -> Dict[str, Any]:
        return self.queue.get_stats()

    def get_belief_stats(self) -> Dict[str, Any]:
        return self.belief_store.get_stats() if self.belief_store else {}
