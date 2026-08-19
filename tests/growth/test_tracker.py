# -*- coding: utf-8 -*-
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.queue import GrowthQueue
from core.growth.collectors.tracker import ResultTracker

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_day5.jsonl")


def main():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
    q = GrowthQueue(queue_file=QUEUE_PATH)
    det_config = {
        "positive_keywords": ["喝了", "做了"],
        "negative_keywords": ["没", "忘了"],
        "min_wait_sec": 0,
        "max_wait_sec": 7200,
    }
    tracker = ResultTracker(q, detection_config=det_config)
    tracker.register_advice("记得多喝水", "drink", "conv_001")
    assert len(tracker.pending) == 1
    tracker.pending[0]["timestamp"] = time.time() - 31 * 60
    result = tracker.check_response("喝了，谢谢", "conv_001")
    assert result is not None
    assert result["is_positive"] is True
    events = q.read_unprocessed()
    tracker_events = [e for e in events if e.event_type == "advice_tracked"]
    assert len(tracker_events) == 1
    assert tracker_events[0].emotional_valence == 2
    assert tracker_events[0].context["is_positive"] is True
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)

    q2 = GrowthQueue(queue_file=QUEUE_PATH)
    tracker2 = ResultTracker(q2, detection_config=det_config)
    tracker2.register_advice("记得睡觉", "rest", "conv_002")
    tracker2.pending[0]["timestamp"] = time.time() - 31 * 60
    result2 = tracker2.check_response("还没，不困", "conv_002")
    assert result2 is not None
    assert result2["is_positive"] is False
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
    print("Step 5.1 passed: generic result tracker works")


if __name__ == "__main__":
    main()
