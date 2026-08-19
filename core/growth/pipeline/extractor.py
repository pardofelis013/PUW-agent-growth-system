# -*- coding: utf-8 -*-
"""core.growth.pipeline.extractor —— 模式提取器（手动触发，只生成 Prompt）。"""
import json
import re
from typing import List, Dict, Any
from core.growth.schema import GrowthEvent
from core.growth.queue import GrowthQueue


class PatternExtractor:
    """模式提取器。

    职责：从队列筛选高热事件 → 生成结构化 Prompt → 提供解析接口。
    不自动调用 LLM。调用方（主程序或手动脚本）决定是否发送 Prompt。
    """

    def __init__(self, queue: GrowthQueue):
        self.queue = queue

    def prepare_extraction(self, hours: int = 24, min_heat: float = 0.5,
                           max_events: int = 30) -> Dict[str, Any]:
        """准备提取任务。返回包含 prompt 和元数据的字典。

        hours 参数预留（后续可按时间窗口过滤），当前版本按 heat 筛选。
        """
        events = self.queue.read_unprocessed()
        hot_events = [e for e in events if e.heat >= min_heat]
        if len(hot_events) < 5:
            return {
                "should_run": False,
                "reason": f"Only {len(hot_events)} hot events (min 5 required)",
                "prompt": "",
                "event_count": len(hot_events),
            }
        selected = hot_events[:max_events]
        prompt = self._build_prompt(selected)
        return {
            "should_run": True,
            "reason": "",
            "prompt": prompt,
            "event_count": len(selected),
            "estimated_input_tokens": len(prompt) // 4,
            "events": selected,
        }

    def _build_prompt(self, events: List[GrowthEvent]) -> str:
        event_texts = []
        for i, e in enumerate(events):
            event_texts.append(
                f"[{i + 1}] Time: {e.timestamp} | Source: {e.source} | "
                f"Type: {e.event_type} | Content: {e.content_raw} | "
                f"Emotion: {e.emotional_valence} | Entities: {', '.join(e.entities)}"
            )
        events_block = "\n".join(event_texts)
        return (
            "Analyze the following agent-user interaction events and extract recurring "
            "behavior/emotion/preference patterns.\n\n"
            f"Events:\n{events_block}\n\n"
            "Requirements:\n"
            "1. Only extract patterns that appear >= 2 times\n"
            "2. Each pattern: description, occurrence_count, confidence (0-1), "
            "related_event_ids (indices), sentiment (positive/negative/neutral)\n"
            "3. Prioritize patterns related to user's emotions, preferences, habits\n"
            "4. Ignore one-time events\n"
            "5. Output strict JSON array, no markdown code blocks\n\n"
            'Example: [{"description": "User expresses fatigue in evenings", '
            '"occurrence_count": 3, "confidence": 0.85, '
            '"related_event_ids": [1, 5, 8], "sentiment": "negative"}]'
        )

    def parse_output(self, raw: str) -> List[Dict[str, Any]]:
        """解析 LLM 返回的 JSON。容错处理，返回结构化模式列表。"""
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        return []
