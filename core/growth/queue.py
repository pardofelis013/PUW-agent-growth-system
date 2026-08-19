# -*- coding: utf-8 -*-
"""core.growth.queue —— 通用 JSONL 事件队列。

设计：
- append 追加写（O(1)）
- mark_processed 用「临时文件 + os.replace」原子替换，避免写入中途崩溃损坏队列
- 单进程内线程安全（threading.Lock 保护读/写/标记）
- 损坏行跳过并计数，不导致整体读取失败

并发性：单进程内线程安全。跨进程并发写请外加文件锁（如 filelock）。
"""
import json
import os
import threading
from typing import List
from .schema import GrowthEvent

DEFAULT_QUEUE_PATH = "core/growth/data/queue.jsonl"


class GrowthQueue:
    def __init__(self, queue_file: str = DEFAULT_QUEUE_PATH):
        self.queue_file = queue_file
        d = os.path.dirname(queue_file)
        if d:  # 纯文件名（无目录）时跳过 makedirs
            os.makedirs(d, exist_ok=True)
        self._lock = threading.Lock()
        self.corrupted_count = 0

    def append(self, event: GrowthEvent) -> str:
        line = json.dumps(event.to_dict(), ensure_ascii=False) + "\n"
        with self._lock:
            with open(self.queue_file, "a", encoding="utf-8") as f:
                f.write(line)
        return event.event_id

    def read_all(self) -> List[GrowthEvent]:
        with self._lock:
            return self._read_all_unlocked()

    def read_unprocessed(self) -> List[GrowthEvent]:
        return [e for e in self.read_all() if not e.processed]

    def mark_processed(self, event_id: str) -> bool:
        with self._lock:
            if not os.path.exists(self.queue_file):
                return False
            lines = []
            found = False
            with open(self.queue_file, "r", encoding="utf-8") as f:
                for line in f:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    try:
                        d = json.loads(stripped)
                        if d.get("event_id") == event_id:
                            d["processed"] = True
                            found = True
                        lines.append(json.dumps(d, ensure_ascii=False))
                    except Exception:
                        lines.append(stripped)  # 损坏行原样保留，不丢数据
            tmp = self.queue_file + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                for line in lines:
                    f.write(line + "\n")
            os.replace(tmp, self.queue_file)
            return found

    def clear(self) -> int:
        """清空队列，返回被清除的事件数。"""
        with self._lock:
            if not os.path.exists(self.queue_file):
                return 0
            n = len(self._read_all_unlocked())
            os.remove(self.queue_file)
            return n

    def get_stats(self) -> dict:
        all_events = self.read_all()
        unprocessed = [e for e in all_events if not e.processed]
        by_source: dict = {}
        by_type: dict = {}
        for e in all_events:
            by_source[e.source] = by_source.get(e.source, 0) + 1
            by_type[e.event_type] = by_type.get(e.event_type, 0) + 1
        return {
            "total": len(all_events),
            "unprocessed": len(unprocessed),
            "by_source": by_source,
            "by_type": by_type,
            "corrupted": self.corrupted_count,
        }

    def _read_all_unlocked(self) -> List[GrowthEvent]:
        events: List[GrowthEvent] = []
        if not os.path.exists(self.queue_file):
            return events
        with open(self.queue_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(GrowthEvent.from_dict(json.loads(line)))
                except Exception:
                    self.corrupted_count += 1
        return events
