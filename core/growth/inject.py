# -*- coding: utf-8 -*-
"""core.growth.inject —— 灵魂注入管线接口（骨架定义接口）。"""
from typing import Optional, Dict, Any, Protocol


class PersonaRenderer(Protocol):
    """灵魂渲染器接口。任何灵魂实现必须遵守此协议。

    骨架层只依赖此接口，不依赖具体实现。渲染逻辑（怎么把模板变成某
    个具体人格的口吻）由灵魂层的 renderer 实现。
    """

    def render_follow_up(self, base_response: str, signal_result: Dict[str, Any]) -> str:
        """将追问信号渲染到基础回复中。"""
        ...

    def render_tracker_note(self, base_response: str, tracker_result: Dict[str, Any]) -> str:
        """渲染追踪备注。"""
        ...


class GrowthInjector:
    """生长注入管线（骨架层）。负责协调采集结果与灵魂渲染器。"""

    def __init__(self, renderer: Optional[PersonaRenderer] = None):
        self.renderer = renderer

    def inject_follow_up(self, base_response: str, signal_result: Optional[Dict[str, Any]]) -> str:
        if not signal_result or not self.renderer:
            return base_response
        return self.renderer.render_follow_up(base_response, signal_result)

    def inject_tracker_note(self, base_response: str, tracker_result: Optional[Dict[str, Any]]) -> str:
        if not tracker_result or not self.renderer:
            return base_response
        return self.renderer.render_tracker_note(base_response, tracker_result)
