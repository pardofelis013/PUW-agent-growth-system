# -*- coding: utf-8 -*-
import sys, os
from datetime import datetime, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.schema import GrowthEvent
from core.growth.queue import GrowthQueue
from core.growth.pipeline.extractor import PatternExtractor

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_day6.jsonl")


def _clean():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)


def _fill(queue, n_low=9, n_hot=6):
    for i in range(n_low):
        queue.append(GrowthEvent(source="user", event_type="dialogue_turn",
                                 content_raw=f"message {i}", heat=0.3))
    for i in range(n_hot):
        queue.append(GrowthEvent(source="user", event_type="dialogue_turn",
                                 content_raw=f"tired evening {i}", entities=["fatigue"],
                                 emotional_valence=-3, heat=1.5))


def test_basic_extraction():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    _fill(q)
    extractor = PatternExtractor(q)
    result = extractor.prepare_extraction(min_heat=0.5)
    assert result["should_run"] is True
    assert result["event_count"] == 6
    assert "Analyze the following" in result["prompt"]
    assert result["estimated_input_tokens"] > 0
    _clean()


def test_insufficient_events_skips():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    extractor = PatternExtractor(q)
    result = extractor.prepare_extraction()
    assert result["should_run"] is False
    assert "min 5 required" in result["reason"]
    _clean()


def test_hours_window_filters():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    old = GrowthEvent(source="user", event_type="dialogue_turn",
                      content_raw="old event 48h ago", heat=1.5)
    old.timestamp = (datetime.now() - timedelta(hours=48)).isoformat()
    q.append(old)
    for i in range(6):
        q.append(GrowthEvent(source="user", event_type="dialogue_turn",
                             content_raw=f"new event {i}", heat=1.5))
    extractor = PatternExtractor(q)
    result = extractor.prepare_extraction(hours=24, min_heat=0.5)
    assert result["should_run"] is True
    assert result["event_count"] == 6
    assert "new event 0" in result["prompt"]
    assert "old event 48h ago" not in result["prompt"]
    _clean()


def test_parse_output_markdown_block():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    extractor = PatternExtractor(q)
    raw = "```json\n[{\"description\": \"User tired\", \"occurrence_count\": 2, \"confidence\": 0.8, \"sentiment\": \"negative\"}]\n```"
    patterns = extractor.parse_output(raw)
    assert len(patterns) == 1
    assert patterns[0]["description"] == "User tired"
    _clean()


def test_parse_output_plain_text_prefix():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    extractor = PatternExtractor(q)
    raw = 'Here are the patterns:\n[{"description": "A", "occurrence_count": 3, "confidence": 0.9, "sentiment": "neutral"}]'
    patterns = extractor.parse_output(raw)
    assert len(patterns) == 1
    assert patterns[0]["confidence"] == 0.9
    _clean()


def test_parse_output_tail_comma_tolerance():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    extractor = PatternExtractor(q)
    raw = '[{"description": "A", "occurrence_count": 2, "confidence": 0.7, "sentiment": "positive"},]'
    patterns = extractor.parse_output(raw)
    assert len(patterns) == 1
    _clean()


def test_parse_output_invalid_returns_empty():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    extractor = PatternExtractor(q)
    assert extractor.parse_output("not json at all") == []
    assert extractor.parse_output("") == []
    assert extractor.parse_output(None) == []
    _clean()


if __name__ == "__main__":
    test_basic_extraction(); print("PASS test_basic_extraction")
    test_insufficient_events_skips(); print("PASS test_insufficient_events_skips")
    test_hours_window_filters(); print("PASS test_hours_window_filters")
    test_parse_output_markdown_block(); print("PASS test_parse_output_markdown_block")
    test_parse_output_plain_text_prefix(); print("PASS test_parse_output_plain_text_prefix")
    test_parse_output_tail_comma_tolerance(); print("PASS test_parse_output_tail_comma_tolerance")
    test_parse_output_invalid_returns_empty(); print("PASS test_parse_output_invalid_returns_empty")
    print("\nDay6 test_extractor.py ALL PASSED")
