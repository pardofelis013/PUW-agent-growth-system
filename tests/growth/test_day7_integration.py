# -*- coding: utf-8 -*-
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.schema import GrowthEvent
from core.growth.queue import GrowthQueue
from core.growth.collectors.env import EnvCollector
from core.growth.collectors.follow_up import FollowUpCollector
from core.growth.collectors.feedback import FeedbackCollector
from core.growth.collectors.tracker import ResultTracker
from core.growth.inject import GrowthInjector


class TestBotRenderer:
    """中性渲染器，模拟某个具体 Agent。"""

    def render_follow_up(self, base_response: str, signal_result: dict) -> str:
        return base_response + f"\n[FU: {signal_result.get('template', '')}]"

    def render_tracker_note(self, base_response: str, tracker_result: dict) -> str:
        return base_response + f"\n[TRACK: {'OK' if tracker_result.get('is_positive') else 'FAIL'}]"


QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_day7.jsonl")


def setup():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
    return GrowthQueue(queue_file=QUEUE_PATH)


def teardown():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)


def test_full_pipeline():
    q = setup()
    env = EnvCollector(q)
    env.collect(session_duration_min=10, response_latency_sec=30)

    testbot_signals = {
        "signal_type": "stress",
        "keywords": ["stressed", "tired"],
        "templates": {"stressed": "Want to talk about it?", "tired": "Take a break?"},
        "max_per_topic": 1,
        "min_interval_sec": 0,
    }
    fu = FollowUpCollector(q, testbot_signals)
    sig_result = fu.collect("I am so stressed", topic="work")
    assert sig_result is not None

    injector = GrowthInjector(renderer=TestBotRenderer())
    response = injector.inject_follow_up("I see.", sig_result)
    assert "Want to talk about it?" in response

    fb_config = {"keywords": ["weird", "not you"], "classifier_map": {"weird": "tone_off"}}
    cmd_config = {"prefixes": {"remember": "/remember "}}
    fb = FeedbackCollector(q, correction_config=fb_config, command_config=cmd_config)
    fb.set_last_agent_response("OK")
    fb.collect_correction("That was weird", turn_id="t1")
    cmd = fb.collect_command("/remember test item")
    assert cmd[0] == "remember"

    track_config = {
        "positive_keywords": ["done", "yes"],
        "negative_keywords": ["no", "not"],
        "min_wait_sec": 0,
        "max_wait_sec": 7200,
    }
    tracker = ResultTracker(q, detection_config=track_config)
    tracker.register_advice("Try restarting", "tech", "conv_1")
    tracker.pending[0]["timestamp"] = time.time() - 31 * 60
    tr_result = tracker.check_response("Yes, done that", "conv_1")
    assert tr_result is not None
    assert tr_result["is_positive"] is True
    response2 = injector.inject_tracker_note("Got it.", tr_result)
    assert "TRACK: OK" in response2

    events = q.read_all()
    sources = {}
    types = {}
    for e in events:
        sources[e.source] = sources.get(e.source, 0) + 1
        types[e.event_type] = types.get(e.event_type, 0) + 1
    assert sources.get("env", 0) >= 1
    assert sources.get("user", 0) >= 3
    assert sources.get("agent", 0) >= 1
    assert types.get("env_snapshot", 0) == 1
    assert types.get("signal_detected", 0) == 1
    assert types.get("feedback", 0) == 1
    assert types.get("advice_given", 0) == 1
    assert types.get("advice_tracked", 0) == 1

    full_dump = "\n".join([str(e.to_dict()) for e in events])
    forbidden = ["帕朵", "主人", "pado", "hermes", "owner"]
    for word in forbidden:
        assert word not in full_dump.lower(), f"Forbidden word '{word}' found in neutral test!"
    teardown()
    print("Step 7.1 passed: full pipeline neutral test")
    print(f"Source distribution: {sources}")
    print(f"Type distribution: {types}")
    print("Forbidden-word check: PASSED")


def test_multi_topic_signals():
    q = setup()
    cfg = {
        "keywords": ["tired", "stressed"],
        "templates": {"tired": "T?", "stressed": "S?"},
        "max_per_topic": 1,
        "min_interval_sec": 0,
    }
    fu = FollowUpCollector(q, cfg)
    r1 = fu.collect("I am tired", topic="work")
    r2 = fu.collect("I am stressed", topic="home")
    assert r1 is not None and r1["topic"] == "work"
    assert r2 is not None and r2["topic"] == "home"
    events = q.read_all()
    assert sum(1 for e in events if e.event_type == "signal_detected") == 2
    teardown()


def test_negative_feedback_and_unexecuted_advice():
    q = setup()
    fb_config = {"keywords": ["weird", "not you"], "classifier_map": {"weird": "tone_off"}}
    fb = FeedbackCollector(q, correction_config=fb_config)
    e = fb.collect_correction("That was weird", turn_id="t1")
    assert e.context["correction_type"] == "tone_off"
    assert e.emotional_valence == -2

    track_config = {
        "positive_keywords": ["done"],
        "negative_keywords": ["not", "forgot"],
        "min_wait_sec": 0,
        "max_wait_sec": 7200,
    }
    tracker = ResultTracker(q, detection_config=track_config)
    tracker.register_advice("Try X", "tech", "conv_9")
    tracker.pending[0]["timestamp"] = time.time() - 31 * 60
    tr = tracker.check_response("Not done yet", "conv_9")
    assert tr is not None and tr["is_positive"] is False
    events = q.read_all()
    tracked = [e for e in events if e.event_type == "advice_tracked"]
    assert tracked[0].emotional_valence == -1
    assert tracked[0].context["is_positive"] is False
    teardown()


def test_skeleton_without_soul():
    from core.growth import schema, queue, inject  # noqa: F401
    from core.growth.collectors import base, signal_detector, env, follow_up, feedback, tracker  # noqa: F401
    from core.growth.pipeline import extractor  # noqa: F401
    print("Step 7.2 passed: core modules import without soul/")


if __name__ == "__main__":
    test_full_pipeline()
    test_multi_topic_signals()
    test_negative_feedback_and_unexecuted_advice()
    test_skeleton_without_soul()
    print("\nDay 7 ALL TESTS PASSED")
