# -*- coding: utf-8 -*-
import sys, os
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.queue import GrowthQueue
from core.growth.collectors.env import EnvCollector

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_env.jsonl")


def _clean():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)


def test_basic_env_snapshot():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    env = EnvCollector(q)
    eid = env.collect(session_duration_min=15.5, response_latency_sec=45)
    events = q.read_unprocessed()
    assert len(events) == 1
    e = events[0]
    assert e.source == "env"
    assert e.event_type == "env_snapshot"
    assert e.context["session_duration_min"] == 15.5
    assert e.context["response_latency_sec"] == 45
    assert e.context["time_of_day"] in ["morning", "afternoon", "evening", "night"]
    assert e.context["is_weekend"] in [True, False]
    assert e.context["hour"] == datetime.now().hour
    assert eid == e.event_id
    _clean()


def test_extra_context():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    env = EnvCollector(q)
    env.collect(extra_context={"weather": "rainy"})
    e = q.read_unprocessed()[0]
    assert e.context["weather"] == "rainy"
    assert "time_of_day" in e.context  # 核心字段不被 extra 覆盖


def test_negative_values_rejected():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    env = EnvCollector(q)
    for kwargs in [{"session_duration_min": -1}, {"response_latency_sec": -0.5}]:
        try:
            env.collect(**kwargs)
            assert False, f"应抛错的参数: {kwargs}"
        except ValueError:
            pass


def test_hour_classification():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    env = EnvCollector(q)
    assert env._classify_hour(5) == "morning"
    assert env._classify_hour(12) == "afternoon"
    assert env._classify_hour(18) == "evening"
    assert env._classify_hour(23) == "night"
    assert env._classify_hour(3) == "night"


if __name__ == "__main__":
    test_basic_env_snapshot(); print("PASS test_basic_env_snapshot")
    test_extra_context(); print("PASS test_extra_context")
    test_negative_values_rejected(); print("PASS test_negative_values_rejected")
    test_hour_classification(); print("PASS test_hour_classification")
    print("\nDay4 test_env.py ALL PASSED")
