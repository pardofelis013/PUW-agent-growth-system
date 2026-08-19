# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.collectors.signal_detector import SignalDetector


def main():
    config = {
        "signal_type": "emotional_distress",
        "keywords": ["tired", "frustrated", "happy"],
        "templates": {
            "tired": "Would you like to take a break?",
            "frustrated": "Is there anything I can help with?",
        },
        "max_per_topic": 1,
        "min_interval_sec": 0,
    }
    det = SignalDetector(config)
    r1 = det.detect("I am so tired today", topic="work")
    assert r1 is not None
    assert r1["matched_keyword"] == "tired"
    assert r1["template"] == "Would you like to take a break?"
    r2 = det.detect("I am tired again", topic="work")
    assert r2 is None, "Same topic should not trigger twice"
    # 修复验证：不同 topic 不应被全局冷却锁锁死
    det.reset_topic("work")
    r4 = det.detect("tired", topic="home")
    assert r4 is not None
    assert r4["topic"] == "home"
    r5 = det.detect("The weather is nice")
    assert r5 is None
    print("Step 2.1 passed: generic signal detector works")


if __name__ == "__main__":
    main()
