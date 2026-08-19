# -*- coding: utf-8 -*-
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.queue import GrowthQueue
from core.growth.collectors.env import EnvCollector
from core.growth.collectors.follow_up import FollowUpCollector
from core.growth.collectors.feedback import FeedbackCollector
from core.growth.collectors.tracker import ResultTracker
from core.growth.inject import GrowthInjector
from core.growth.bridge import GrowthBridge

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_bridge.jsonl")


class TestBotRenderer:
    def render_follow_up(self, base_response, signal_result):
        return base_response + f"\n[FU: {signal_result.get('template', '')}]"

    def render_tracker_note(self, base_response, tracker_result):
        return base_response + f"\n[TRACK: {'OK' if tracker_result.get('is_positive') else 'FAIL'}]"

    def render_belief_influence(self, base_response, beliefs):
        return base_response


def _make_bridge():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
    q = GrowthQueue(queue_file=QUEUE_PATH)
    env = EnvCollector(q)
    follow_up = FollowUpCollector(q, {
        "signal_type": "stress",
        "keywords": ["tired", "stressed"],
        "templates": {"tired": "Want to take a break?", "stressed": "Talk about it?"},
        "max_per_topic": 1,
        "min_interval_sec": 0,
    })
    feedback = FeedbackCollector(q,
                                 correction_config={"keywords": ["weird"], "classifier_map": {"weird": "tone_off"}},
                                 command_config={"prefixes": {"remember": "/remember "}})
    tracker = ResultTracker(q, detection_config={"positive_keywords": ["done"],
                                                 "negative_keywords": ["not"],
                                                 "min_wait_sec": 0, "max_wait_sec": 7200})
    injector = GrowthInjector(renderer=TestBotRenderer())
    bridge = GrowthBridge(queue=q, env_collector=env, follow_up_collector=follow_up,
                          feedback_collector=feedback, tracker=tracker, injector=injector)
    return bridge, q


def _clean():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)


def test_before_response_collects():
    bridge, q = _make_bridge()
    bridge.on_session_start()
    results = bridge.before_response("I am so tired", topic="work")
    assert results["follow_up"] is not None
    assert results["follow_up"]["matched_keyword"] == "tired"
    events = q.read_all()
    assert any(e.event_type == "signal_detected" for e in events)
    _clean()


def test_after_response_injects():
    bridge, q = _make_bridge()
    bridge.on_session_start()
    bridge.before_response("I am so tired", topic="work")
    final = bridge.after_response("I see.", "I am so tired", topic="work")
    assert "Want to take a break?" in final
    events = q.read_all()
    assert any(e.event_type == "env_snapshot" for e in events)
    _clean()


def test_feedback_and_command():
    bridge, q = _make_bridge()
    bridge.on_session_start()
    results = bridge.before_response("That was weird", topic="work")
    assert results["feedback"] is not None
    assert results["feedback"].context["correction_type"] == "tone_off"
    r2 = bridge.before_response("/remember test item", topic="work")
    assert r2["command"] is not None
    assert r2["command"][0] == "remember"
    _clean()


def test_advice_tracking():
    bridge, q = _make_bridge()
    bridge.on_session_start()
    bridge.on_advice_given("Try restarting", "tech", conv_id="default")
    bridge.tracker.pending[0]["timestamp"] = time.time() - 31 * 60
    results = bridge.before_response("Yes done that", topic="work")
    assert results["tracker"] is not None
    assert results["tracker"]["is_positive"] is True
    _clean()


def test_get_stats():
    bridge, q = _make_bridge()
    bridge.on_session_start()
    bridge.before_response("hello", topic="work")
    bridge.after_response("hi", "hello", topic="work")
    qs = bridge.get_queue_stats()
    assert qs["total"] >= 1
    _clean()


if __name__ == "__main__":
    test_before_response_collects(); print("PASS test_before_response_collects")
    test_after_response_injects(); print("PASS test_after_response_injects")
    test_feedback_and_command(); print("PASS test_feedback_and_command")
    test_advice_tracking(); print("PASS test_advice_tracking")
    test_get_stats(); print("PASS test_get_stats")
    print("\nDay10 test_bridge.py ALL PASSED")
