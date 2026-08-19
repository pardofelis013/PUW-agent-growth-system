# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.queue import GrowthQueue
from core.growth.collectors.follow_up import FollowUpCollector

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_day2.jsonl")


def main():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
    q = GrowthQueue(queue_file=QUEUE_PATH)
    pado_config = {
        "signal_type": "emotional_distress",
        "keywords": ["累", "烦", "开心"],
        "templates": {
            "累": "今天是不是工作特别多呀?",
            "烦": "发生什么事了吗?",
        },
        "max_per_topic": 1,
        "min_interval_sec": 0,
    }
    collector = FollowUpCollector(q, pado_config)
    result = collector.collect("今天好累", topic="work")
    assert result is not None
    assert result["matched_keyword"] == "累"
    assert result["template"] == "今天是不是工作特别多呀?"
    events = q.read_unprocessed()
    assert len(events) == 1
    assert events[0].event_type == "signal_detected"
    assert "累" in events[0].entities
    assert events[0].context["template"] == "今天是不是工作特别多呀?"
    assert "response" not in str(result).lower()
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
    print("Step 2.2 passed: follow-up collector only writes queue, does not touch response")


if __name__ == "__main__":
    main()
