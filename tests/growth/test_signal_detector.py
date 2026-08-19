# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.collectors.signal_detector import SignalDetector


def test_basic():
    config = {
        "signal_type": "emotional_distress",
        "keywords": ["tired", "frustrated", "happy"],
        "templates": {"tired": "break?", "frustrated": "help?"},
        "max_per_topic": 1,
        "min_interval_sec": 0,
    }
    det = SignalDetector(config)
    r1 = det.detect("I am so tired today", topic="work")
    assert r1 is not None and r1["matched_keyword"] == "tired"
    assert r1["template"] == "break?"
    assert det.detect("I am tired again", topic="work") is None


def test_different_topic_not_locked():
    config = {"keywords": ["tired", "happy"], "templates": {},
              "max_per_topic": 10, "min_interval_sec": 1800}
    det = SignalDetector(config)
    assert det.detect("I am tired", topic="work") is not None
    assert det.detect("I am happy", topic="home") is not None  # 不被 work 冷却锁


def test_cooldown_window():
    config = {"keywords": ["tired"], "templates": {},
              "max_per_topic": 10, "min_interval_sec": 3600}
    det = SignalDetector(config)
    assert det.detect("tired", topic="work") is not None
    assert det.detect("tired", topic="work") is None  # 冷却期内


def test_negation():
    config = {"keywords": ["累", "开心"], "negations": ["不", "没", "别"],
              "templates": {}, "max_per_topic": 10, "min_interval_sec": 0}
    det = SignalDetector(config)
    assert det.detect("我不累", topic="work") is None        # 否定不误报
    assert det.detect("一点都不累", topic="work") is None
    assert det.detect("我好累", topic="work") is not None    # 肯定命中
    assert det.detect("累并开心", topic="work") is not None


def test_long_keyword_priority():
    config = {"keywords": ["累", "太累"],
              "templates": {"太累": "long", "累": "short"},
              "max_per_topic": 10, "min_interval_sec": 0}
    det = SignalDetector(config)
    r = det.detect("我太累了", topic="work")
    assert r["matched_keyword"] == "太累"


def test_case_insensitive():
    config = {"keywords": ["Tired"], "templates": {},
              "max_per_topic": 10, "min_interval_sec": 0, "case_sensitive": False}
    det = SignalDetector(config)
    assert det.detect("I am tired", topic="work") is not None


def test_no_signal():
    config = {"keywords": ["累"], "templates": {},
              "max_per_topic": 10, "min_interval_sec": 0}
    det = SignalDetector(config)
    assert det.detect("The weather is nice") is None


if __name__ == "__main__":
    test_basic(); print("PASS test_basic")
    test_different_topic_not_locked(); print("PASS test_different_topic_not_locked")
    test_cooldown_window(); print("PASS test_cooldown_window")
    test_negation(); print("PASS test_negation")
    test_long_keyword_priority(); print("PASS test_long_keyword_priority")
    test_case_insensitive(); print("PASS test_case_insensitive")
    test_no_signal(); print("PASS test_no_signal")
    print("\nDay2 test_signal_detector.py ALL PASSED")
