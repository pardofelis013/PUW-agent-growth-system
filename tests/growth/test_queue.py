# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.schema import GrowthEvent
from core.growth.queue import GrowthQueue

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue.jsonl")


def main():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
    q = GrowthQueue(queue_file=QUEUE_PATH)
    e1 = GrowthEvent(source="user", content_raw="Test message", emotional_valence=-2)
    eid = q.append(e1)
    assert len(eid) == 8
    unproc = q.read_unprocessed()
    assert len(unproc) == 1
    assert unproc[0].content_raw == "Test message"
    all_e = q.read_all()
    assert len(all_e) == 1
    q.mark_processed(eid)
    unproc2 = q.read_unprocessed()
    assert len(unproc2) == 0
    stats = q.get_stats()
    assert stats["total"] == 1
    assert stats["unprocessed"] == 0
    assert stats["by_source"]["user"] == 1
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
    print("Step 1.3 passed: generic queue works")


if __name__ == "__main__":
    main()
