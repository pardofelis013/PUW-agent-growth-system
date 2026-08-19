# -*- coding: utf-8 -*-
"""core.growth.collectors.env —— 环境感知采集器（骨架层）。"""
from datetime import datetime
from core.growth.collectors.base import BaseCollector
from core.growth.schema import GrowthEvent


class EnvCollector(BaseCollector):
    """环境感知采集器。采集时间、会话时长、响应延迟等上下文，零业务语义。"""

    def collect(self, session_duration_min: float = 0,
                response_latency_sec: float = 0,
                extra_context: dict = None) -> str:
        now = datetime.now()
        ctx = extra_context or {}
        ctx.update({
            "time_of_day": self._classify_hour(now.hour),
            "day_of_week": now.strftime("%A"),
            "is_weekend": now.weekday() >= 5,
            "hour": now.hour,
            "session_duration_min": session_duration_min,
            "response_latency_sec": response_latency_sec,
        })
        event = GrowthEvent(
            source="env",
            event_type="env_snapshot",
            content_raw=f"Time context: {now.strftime('%H:%M')} {now.strftime('%A')}",
            entities=["time_context"],
            context=ctx,
            heat=0.5,
        )
        return self.queue.append(event)

    def _classify_hour(self, hour: int) -> str:
        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 18:
            return "afternoon"
        elif 18 <= hour < 23:
            return "evening"
        else:
            return "night"
