# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.queue import GrowthQueue
from core.growth.collectors.feedback import FeedbackCollector

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_day4_2.jsonl")


def main():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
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
    cmd = fb.collect_command("# 记住我喜欢喝奶茶")
    assert cmd is not None
    assert cmd[0] == "remember"
    assert cmd[1]["content"] == "我喜欢喝奶茶"
    cmd2 = fb.collect_command("今天天气不错")
    assert cmd2 is None
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
    print("Step 4.2 passed: feedback collector works")


if __name__ == "__main__":
    main()
