# -*- coding: utf-8 -*-
"""core.growth.pipeline.extractor —— 模式提取器（手动触发，只生成 Prompt）。"""
import json
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any
from core.growth.schema import GrowthEvent
from core.growth.queue import GrowthQueue


class PatternExtractor:
    """模式提取器。

    职责：从队列筛选「高热 + 时间窗口内」事件 → 生成结构化 Prompt → 提供解析接口。
    不自动调用 LLM。调用方决定是否发送 Prompt。
    """

    def __init__(self, queue: GrowthQueue):
        self.queue = queue

    def prepare_extraction(self, hours: int = 24, min_heat: float = 0.5,
                           max_events: int = 30) -> Dict[str, Any]:
        """准备提取任务。返回包含 prompt 和元数据的字典。

        筛选条件：heat >= min_heat 且（若 hours>0）事件时间在 hours 小时内。
        """
        events = self.queue.read_unprocessed()
        cutoff = datetime.now() - timedelta(hours=hours) if hours and hours > 0 else None
        hot_events: List[GrowthEvent] = []
        for e in events:
            if e.heat < min_heat:
                continue
            if cutoff is not None:
                try:
                    ts = datetime.fromisoformat(e.timestamp)
                    if ts < cutoff:
                        continue
                except (ValueError, TypeError):
                    pass  # 时间解析失败则不过滤（宽松处理，不丢事件）
            hot_events.append(e)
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
        if not raw or not raw.strip():
            return []
        # 剥离 markdown 代码块（```json ... ``` / ``` ... ```）
        block = re.search(r"```(?:json)?\s*(.*?)```", raw, re.DOTALL)
        if block:
            raw = block.group(1)
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if not match:
            return []
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            # 修复尾逗号后重试（LLM 常见输出错误）
            try:
                fixed = re.sub(r",\s*([\]}])", r"\1", match.group())
                return json.loads(fixed)
            except json.JSONDecodeError:
                return []
