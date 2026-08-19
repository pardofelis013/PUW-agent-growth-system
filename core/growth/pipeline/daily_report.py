# -*- coding: utf-8 -*-
"""core.growth.pipeline.daily_report —— 生长日报生成器（骨架层）。

产出中性结构化数据，渲染风格由灵魂层（style_config）覆盖。
"""
from typing import Dict, Any, List
from datetime import datetime
from core.growth.queue import GrowthQueue
from core.growth.belief_store import BeliefStore


class DailyReport:
    """生长日报生成器。generate 产数据，to_text 渲染（中性默认 / 灵魂风格）。"""

    def __init__(self, queue: GrowthQueue, belief_store: BeliefStore = None):
        self.queue = queue
        self.belief_store = belief_store

    def generate(self) -> Dict[str, Any]:
        stats = self.queue.get_stats()
        events = self.queue.read_unprocessed()
        by_type = {}
        by_source = {}
        emotional_sum = 0
        emotional_count = 0
        hot_events = []
        for e in events:
            by_type[e.event_type] = by_type.get(e.event_type, 0) + 1
            by_source[e.source] = by_source.get(e.source, 0) + 1
            if e.emotional_valence != 0:
                emotional_sum += e.emotional_valence
                emotional_count += 1
            if e.heat >= 1.5:
                hot_events.append(e)
        avg_emotion = emotional_sum / emotional_count if emotional_count > 0 else 0
        belief_stats = self.belief_store.get_stats() if self.belief_store else {}
        pending_beliefs = self.belief_store.list_all(status="pending") if self.belief_store else []
        return {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "stats": {
                "total_events": stats["total"],
                "unprocessed_events": stats["unprocessed"],
                "by_type": by_type,
                "by_source": by_source,
                "avg_emotional_valence": round(avg_emotion, 2),
                "hot_event_count": len(hot_events),
            },
            "hot_events": [e.to_dict() for e in hot_events[:10]],
            "belief_stats": belief_stats,
            "pending_beliefs": pending_beliefs[:5],
            "actions": {
                "can_extract_patterns": len(hot_events) >= 5,
                "can_review_beliefs": len(pending_beliefs) > 0,
            },
        }

    def to_text(self, report: Dict[str, Any], style_config: Dict[str, Any] = None) -> str:
        """将结构化报告转为文本。有 style_config 则走灵魂风格，否则中性格式。"""
        if style_config:
            return self._render_with_style(report, style_config)
        lines = [
            f"Growth Daily Report - {report['date']}",
            "",
            f"Total events: {report['stats']['total_events']}",
            f"Unprocessed: {report['stats']['unprocessed_events']}",
            f"Avg emotion: {report['stats']['avg_emotional_valence']}",
            f"Hot events: {report['stats']['hot_event_count']}",
            "",
            "Hot events:",
        ]
        for e in report["hot_events"]:
            lines.append(f"- {e['event_type']}: {e['content_raw'][:50]}")
        if report["pending_beliefs"]:
            lines.extend(["", "Pending beliefs awaiting confirmation:"])
            for b in report["pending_beliefs"]:
                lines.append(f"- {b['text']} (confidence: {b['confidence']})")
        return "\n".join(lines)

    def _render_with_style(self, report: Dict[str, Any], style: Dict[str, Any]) -> str:
        template = style.get("template", "")
        replacements = {
            "{date}": report["date"],
            "{total}": str(report["stats"]["total_events"]),
            "{unprocessed}": str(report["stats"]["unprocessed_events"]),
            "{hot_count}": str(report["stats"]["hot_event_count"]),
        }
        result = template
        for key, val in replacements.items():
            result = result.replace(key, val)
        return result
