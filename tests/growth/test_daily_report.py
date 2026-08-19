# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.queue import GrowthQueue
from core.growth.belief_store import BeliefStore
from core.growth.pipeline.daily_report import DailyReport
from core.growth.schema import GrowthEvent

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_day11.jsonl")
STORE_PATH = os.path.join(os.path.dirname(__file__), "test_beliefs_day11.json")


def _clean():
    for p in [QUEUE_PATH, STORE_PATH]:
        if os.path.exists(p):
            os.remove(p)


def test_generate():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    store = BeliefStore(store_path=STORE_PATH)
    for i in range(3):
        q.append(GrowthEvent(source="user", event_type="dialogue_turn",
                             content_raw=f"msg {i}", heat=0.5))
    for i in range(5):
        q.append(GrowthEvent(source="user", event_type="signal_detected",
                             content_raw=f"hot {i}", heat=2.0, emotional_valence=-3))
    store.add({"belief_id": "b001", "text": "Test pending", "confidence": 0.8,
               "status": "pending", "created_at": "2026-08-19T21:00:00", "tags": []})
    report = DailyReport(q, store).generate()
    assert report["stats"]["total_events"] == 8
    assert report["stats"]["hot_event_count"] == 5
    assert report["stats"]["avg_emotional_valence"] == -3.0
    assert len(report["pending_beliefs"]) == 1
    assert report["actions"]["can_extract_patterns"] is True
    assert report["actions"]["can_review_beliefs"] is True
    _clean()


def test_neutral_text():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    store = BeliefStore(store_path=STORE_PATH)
    for i in range(2):
        q.append(GrowthEvent(source="user", event_type="dialogue_turn",
                             content_raw=f"m{i}", heat=0.5))
    report = DailyReport(q, store).generate()
    text = DailyReport(q, store).to_text(report)
    assert "Growth Daily Report" in text
    assert "Hot events:" in text
    _clean()


def test_styled_text():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    store = BeliefStore(store_path=STORE_PATH)
    for i in range(6):
        q.append(GrowthEvent(source="user", event_type="dialogue_turn",
                             content_raw=f"m{i}", heat=0.5))
    report = DailyReport(q, store).generate()
    pado_style = {"template": "帕朵日报{date}\n今天有{total} 个事件~"}
    pado_text = DailyReport(q, store).to_text(report, style_config=pado_style)
    assert "帕朵日报" in pado_text
    assert "今天有6 个事件" in pado_text
    _clean()


if __name__ == "__main__":
    test_generate(); print("PASS test_generate")
    test_neutral_text(); print("PASS test_neutral_text")
    test_styled_text(); print("PASS test_styled_text")
    print("\nDay11 test_daily_report.py ALL PASSED")
