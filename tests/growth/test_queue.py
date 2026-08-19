# -*- coding: utf-8 -*-
import sys, os, threading
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.schema import GrowthEvent
from core.growth.queue import GrowthQueue

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue.jsonl")


def _clean():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)


def test_basic():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    e1 = GrowthEvent(source="user", content_raw="Test message", emotional_valence=-2)
    eid = q.append(e1)
    assert len(eid) == 8
    unproc = q.read_unprocessed()
    assert len(unproc) == 1
    assert unproc[0].content_raw == "Test message"
    assert len(q.read_all()) == 1
    q.mark_processed(eid)
    assert len(q.read_unprocessed()) == 0
    stats = q.get_stats()
    assert stats["total"] == 1
    assert stats["unprocessed"] == 0
    assert stats["by_source"]["user"] == 1
    _clean()


def test_schema_validation():
    for kwargs in [{"source": "pado"}, {"event_type": "not_a_type"},
                   {"emotional_valence": 6.0}, {"emotional_arousal": 9.9},
                   {"heat": -1.0}, {"plugin_confidence": 1.5}]:
        try:
            GrowthEvent(**kwargs)
            assert False, f"应抛错的字段: {kwargs}"
        except (ValueError, TypeError):
            pass
    e = GrowthEvent(source="user", event_type="dialogue_turn",
                    emotional_valence=-3, heat=1.5)
    assert e.emotional_valence == -3.0


def test_from_dict_roundtrip_and_normalize():
    d = {"source": "user", "event_type": "dialogue_turn", "content_raw": "hi",
         "emotional_valence": "2", "heat": "1.5", "entities": "not_a_list",
         "context": None, "unknown_field": "ignored"}
    e = GrowthEvent.from_dict(d)
    assert e.emotional_valence == 2.0
    assert e.heat == 1.5
    assert e.entities == []
    assert e.context == {}


def test_corrupted_line_skipped():
    _clean()
    with open(QUEUE_PATH, "w", encoding="utf-8") as f:
        f.write("{invalid json}\n")
        f.write('{"source": "user", "event_type": "dialogue_turn", "content_raw": "ok"}\n')
    q = GrowthQueue(queue_file=QUEUE_PATH)
    events = q.read_all()
    assert len(events) == 1
    assert events[0].content_raw == "ok"
    assert q.corrupted_count == 1
    _clean()


def test_concurrent_append():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    errors = []

    def worker(n):
        try:
            for i in range(20):
                q.append(GrowthEvent(source="user", content_raw=f"w{n}-{i}"))
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert len(q.read_all()) == 100
    _clean()


def test_empty_queue():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    assert q.read_all() == []
    assert q.read_unprocessed() == []
    assert q.get_stats()["total"] == 0
    assert q.mark_processed("nonexistent") is False
    assert q.clear() == 0
    _clean()


def test_clear():
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    for i in range(3):
        q.append(GrowthEvent(source="user", content_raw=f"m{i}"))
    assert q.clear() == 3
    assert q.read_all() == []
    _clean()


if __name__ == "__main__":
    test_basic(); print("PASS test_basic")
    test_schema_validation(); print("PASS test_schema_validation")
    test_from_dict_roundtrip_and_normalize(); print("PASS test_from_dict_roundtrip_and_normalize")
    test_corrupted_line_skipped(); print("PASS test_corrupted_line_skipped")
    test_concurrent_append(); print("PASS test_concurrent_append")
    test_empty_queue(); print("PASS test_empty_queue")
    test_clear(); print("PASS test_clear")
    print("\nDay1 test_queue.py ALL PASSED")
