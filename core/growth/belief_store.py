# -*- coding: utf-8 -*-
"""core.growth.belief_store —— 通用信念存储（骨架层）。

职责：信念的增删改查、冲突检测、按上下文检索。零业务语义，任何 Agent 均可使用。
"""
import json
import os
import threading
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple

DEFAULT_STORE_PATH = "core/growth/data/beliefs.json"
REQUIRED_FIELDS = {"belief_id", "text", "confidence", "status", "created_at"}


class BeliefStore:
    """通用信念存储。线程安全（读写均加锁），保存用原子写。"""

    def __init__(self, store_path: str = DEFAULT_STORE_PATH):
        self.store_path = store_path
        self.beliefs: List[Dict[str, Any]] = []
        self._lock = threading.Lock()
        self._ensure_dir()
        self._load()

    def _ensure_dir(self):
        d = os.path.dirname(self.store_path)
        if d:
            os.makedirs(d, exist_ok=True)

    def _load(self):
        if not os.path.exists(self.store_path):
            self.beliefs = []
            return
        try:
            with open(self.store_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.beliefs = data if isinstance(data, list) else []
        except (json.JSONDecodeError, IOError):
            self.beliefs = []

    def _save(self):
        tmp = self.store_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.beliefs, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.store_path)

    def add(self, belief: Dict[str, Any]) -> Tuple[bool, str]:
        """添加信念，自动检测与现有信念的冲突。返回 (success, reason)。"""
        with self._lock:
            missing = REQUIRED_FIELDS - set(belief.keys())
            if missing:
                return False, f"Missing required fields: {sorted(missing)}"
            conflict = self._detect_conflict(belief["text"])
            if conflict:
                return False, f"Conflict with existing belief: {conflict['text']}"
            self.beliefs.append(belief)
            self._save()
            return True, "Added"

    def update(self, belief_id: str, updates: Dict[str, Any]) -> bool:
        with self._lock:
            for b in self.beliefs:
                if b.get("belief_id") == belief_id:
                    b.update(updates)
                    b["updated_at"] = datetime.now().isoformat()
                    self._save()
                    return True
            return False

    def get(self, belief_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            return next((b for b in self.beliefs if b.get("belief_id") == belief_id), None)

    def list_all(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            if status:
                return [b for b in self.beliefs if b.get("status") == status]
            return list(self.beliefs)

    def get_relevant(self, context: Dict[str, Any], limit: int = 3) -> List[Dict[str, Any]]:
        """根据上下文检索相关信念。当前为关键词匹配（topic/entities/time 与 tags 交集打分）。"""
        context_topics = set(context.get("topics", []))
        context_entities = set(context.get("entities", []))
        context_time = context.get("time_of_day", "")
        with self._lock:
            scored = []
            for b in self.beliefs:
                if b.get("status") != "confirmed":
                    continue
                score = 0
                belief_tags = set(b.get("tags", []))
                if context_topics & belief_tags:
                    score += 2
                if context_entities & belief_tags:
                    score += 3
                if context_time and context_time in belief_tags:
                    score += 1
                if score > 0:
                    scored.append((score, b))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [b for _, b in scored[:limit]]

    def delete(self, belief_id: str) -> bool:
        with self._lock:
            original_len = len(self.beliefs)
            self.beliefs = [b for b in self.beliefs if b.get("belief_id") != belief_id]
            if len(self.beliefs) < original_len:
                self._save()
                return True
            return False

    def _detect_conflict(self, new_text: str) -> Optional[Dict[str, Any]]:
        """简单冲突检测：文本互相包含且长度足够（避免短词误报）。"""
        new_lower = new_text.lower()
        for b in self.beliefs:
            existing = b.get("text", "").lower()
            if new_lower in existing or existing in new_lower:
                if len(new_lower) > 5 and len(existing) > 5:
                    return b
        return None

    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            statuses = {}
            for b in self.beliefs:
                s = b.get("status", "unknown")
                statuses[s] = statuses.get(s, 0) + 1
            return {"total": len(self.beliefs), "by_status": statuses}
