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
        """采集环境快照事件入队，返回 event_id。

        参数校验：负数时长/延迟直接抛错（面向实物：脏数据在入口被挡）。
        """
        if session_duration_min < 0:
            raise ValueError(f"session_duration_min must be >= 0, got {session_duration_min}")
        if response_latency_sec < 0:
            raise ValueError(f"response_latency_sec must be >= 0, got {response_latency_sec}")
        now = datetime.now()
        ctx = dict(extra_context) if extra_context else {}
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
