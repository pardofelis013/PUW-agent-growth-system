# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.queue import GrowthQueue
from core.growth.collectors.feedback import FeedbackCollector

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_day4_2.jsonl")


def _clean():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)


def test_basic():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    corr_config = {
        "keywords": ["不像你", "怪怪的", "太冷淡"],
        "classifier_map": {"冷淡": "tone_too_cold", "不像你": "personality_mismatch"},
    }
    cmd_config = {"prefixes": {"remember": "# 记住", "like": "# 我喜欢"}}
    fb = FeedbackCollector(q, correction_config=corr_config, command_config=cmd_config)
    fb.set_last_agent_response("哦")
    event = fb.collect_correction("你刚才不像你", turn_id="t5")
    assert event is not None
    assert event.event_type == "feedback"
    assert event.context["correction_type"] == "personality_mismatch"
    assert event.context["agent_original_response"] == "哦"
    cmd = fb.collect_command("# 记住 UserA prefers coffee")
    assert cmd is not None
    assert cmd[0] == "remember"
    assert cmd[1]["content"] == "UserA prefers coffee"
    assert fb.collect_command("今天天气不错") is None
    _clean()


def test_long_prefix_priority():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    cmd_config = {"prefixes": {"remember": "# 记住", "short": "# 记"}}
    fb = FeedbackCollector(q, command_config=cmd_config)
    cmd = fb.collect_command("# 记住喝水")
    assert cmd[0] == "remember", "长前缀应优先匹配"
    assert cmd[1]["content"] == "喝水"
    cmd2 = fb.collect_command("# 记事本")
    assert cmd2[0] == "short"
    _clean()


def test_empty_message():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    fb = FeedbackCollector(q)
    assert fb.collect_correction("") is None
    assert fb.collect_correction("   ") is None
    assert fb.collect_command("") is None
    assert fb.collect_command(None) is None
    _clean()


def test_no_config_no_match():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    fb = FeedbackCollector(q)
    assert fb.collect_correction("随便说点什么") is None
    assert fb.collect_command("随便说点什么") is None
    _clean()


if __name__ == "__main__":
    test_basic(); print("PASS test_basic")
    test_long_prefix_priority(); print("PASS test_long_prefix_priority")
    test_empty_message(); print("PASS test_empty_message")
    test_no_config_no_match(); print("PASS test_no_config_no_match")
    print("\nDay4 test_feedback.py ALL PASSED")
