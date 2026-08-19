# -*- coding: utf-8 -*-
"""core.growth.schema —— 通用生长事件定义（零帕朵语义）。"""
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional
from datetime import datetime
import uuid


@dataclass
class GrowthEvent:
    """通用生长事件。零业务语义，任何 Agent 系统均可使用。

    字段语义完全中性：不出现 owner / pado / hermes 等专属名词。
    """

    event_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    source: str = "unknown"          # 谁产生的：user / agent / env / system
    source_id: str = ""              # 具体端/会话标识
    event_type: str = "generic"      # generic / dialogue_turn / env_snapshot /
                                     # signal_detected / feedback / command /
                                     # advice_given / advice_tracked
    content_raw: str = ""
    entities: List[str] = field(default_factory=list)
    emotional_valence: float = 0.0   # -5 ~ +5
    emotional_arousal: float = 0.0   # 0 ~ 5
    context: Dict = field(default_factory=dict)
    plugin_name: str = ""
    plugin_confidence: float = 1.0
    processed: bool = False
    heat: float = 1.0                # 1.0 = 普通，>1.5 = 高热

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "GrowthEvent":
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
