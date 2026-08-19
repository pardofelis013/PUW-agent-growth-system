# -*- coding: utf-8 -*-
"""core.growth.schema —— 通用生长事件定义（零帕朵语义）。

本模块定义 GrowthEvent 数据结构，带字段校验，保证写入队列的数据合法。
"""
from dataclasses import dataclass, field, asdict
from typing import List, Dict
from datetime import datetime
import uuid

# 合法枚举（骨架层允许的事件来源与类型，可扩展）
SOURCE_TYPES = {"user", "agent", "env", "system", "unknown"}
EVENT_TYPES = {
    "generic",
    "dialogue_turn",
    "env_snapshot",
    "signal_detected",
    "feedback",
    "command",
    "advice_given",
    "advice_tracked",
}

_VALENCE_RANGE = (-5.0, 5.0)
_AROUSAL_RANGE = (0.0, 5.0)
_HEAT_RANGE = (0.0, 100.0)


@dataclass
class GrowthEvent:
    """通用生长事件。零业务语义，任何 Agent 系统均可使用。

    字段语义完全中性：不出现 owner / pado / hermes 等专属名词。
    构造时做合法性校验，非法数据立即抛错（面向实物：脏数据不入库）。
    """

    event_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    source: str = "unknown"          # user / agent / env / system
    source_id: str = ""              # 具体端/会话标识
    event_type: str = "generic"
    content_raw: str = ""
    entities: List[str] = field(default_factory=list)
    emotional_valence: float = 0.0   # -5 ~ +5
    emotional_arousal: float = 0.0   # 0 ~ 5
    context: Dict = field(default_factory=dict)
    plugin_name: str = ""
    plugin_confidence: float = 1.0
    processed: bool = False
    heat: float = 1.0                # 1.0 = 普通，>1.5 = 高热

    def __post_init__(self):
        if self.source not in SOURCE_TYPES:
            raise ValueError(
                f"invalid source: {self.source!r} (allowed {sorted(SOURCE_TYPES)})"
            )
        if self.event_type not in EVENT_TYPES:
            raise ValueError(
                f"invalid event_type: {self.event_type!r} (allowed {sorted(EVENT_TYPES)})"
            )
        if not (_VALENCE_RANGE[0] <= self.emotional_valence <= _VALENCE_RANGE[1]):
            raise ValueError(
                f"emotional_valence {self.emotional_valence} out of range {_VALENCE_RANGE}"
            )
        if not (_AROUSAL_RANGE[0] <= self.emotional_arousal <= _AROUSAL_RANGE[1]):
            raise ValueError(
                f"emotional_arousal {self.emotional_arousal} out of range {_AROUSAL_RANGE}"
            )
        if not (_HEAT_RANGE[0] <= self.heat <= _HEAT_RANGE[1]):
            raise ValueError(f"heat {self.heat} out of range {_HEAT_RANGE}")
        if not isinstance(self.entities, list):
            raise TypeError("entities must be a list")
        if not isinstance(self.context, dict):
            raise TypeError("context must be a dict")
        if not (0.0 <= self.plugin_confidence <= 1.0):
            raise ValueError(
                f"plugin_confidence {self.plugin_confidence} out of range [0, 1]"
            )

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "GrowthEvent":
        """从字典重建事件。做类型归一化 + 未知字段忽略，保证健壮。"""
        if not isinstance(d, dict):
            raise TypeError(f"from_dict expects dict, got {type(d).__name__}")
        known = set(cls.__dataclass_fields__)
        cleaned = {k: d[k] for k in known if k in d}
        if not isinstance(cleaned.get("entities", []), list):
            cleaned["entities"] = []
        if not isinstance(cleaned.get("context", {}), dict):
            cleaned["context"] = {}
        for num_field in ("emotional_valence", "emotional_arousal", "heat", "plugin_confidence"):
            if num_field in cleaned and cleaned[num_field] is not None:
                try:
                    cleaned[num_field] = float(cleaned[num_field])
                except (TypeError, ValueError):
                    cleaned[num_field] = 0.0
        return cls(**cleaned)
