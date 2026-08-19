# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.belief_store import BeliefStore

STORE_PATH = os.path.join(os.path.dirname(__file__), "test_beliefs.json")


def setup():
    if os.path.exists(STORE_PATH):
        os.remove(STORE_PATH)
    return BeliefStore(store_path=STORE_PATH)


def teardown():
    if os.path.exists(STORE_PATH):
        os.remove(STORE_PATH)


def test_add_and_get():
    store = setup()
    belief = {
        "belief_id": "b001",
        "text": "UserA feels tired in evenings",
        "confidence": 0.85,
        "status": "confirmed",
        "created_at": "2026-08-19T21:00:00",
        "tags": ["fatigue", "evening", "user_preference"],
    }
    ok, reason = store.add(belief)
    assert ok, reason
    retrieved = store.get("b001")
    assert retrieved["text"] == "UserA feels tired in evenings"
    teardown()


def test_conflict_detection():
    store = setup()
    store.add({"belief_id": "b001", "text": "UserA feels tired in evenings",
               "confidence": 0.8, "status": "confirmed",
               "created_at": "2026-08-19T21:00:00", "tags": ["fatigue"]})
    ok, reason = store.add({"belief_id": "b002", "text": "UserA feels tired",
                            "confidence": 0.9, "status": "confirmed",
                            "created_at": "2026-08-19T21:01:00", "tags": ["fatigue"]})
    assert not ok, f"Should detect conflict: {reason}"
    assert "Conflict" in reason
    teardown()


def test_get_relevant():
    store = setup()
    store.add({"belief_id": "b001", "text": "UserA tired evening",
               "confidence": 0.8, "status": "confirmed",
               "created_at": "2026-08-19T21:00:00", "tags": ["fatigue", "evening"]})
    store.add({"belief_id": "b002", "text": "UserA likes coffee",
               "confidence": 0.9, "status": "confirmed",
               "created_at": "2026-08-19T21:00:00", "tags": ["coffee", "preference"]})
    results = store.get_relevant({"topics": ["fatigue"], "entities": ["evening"]})
    assert len(results) == 1
    assert results[0]["belief_id"] == "b001"
    teardown()


def test_list_by_status():
    store = setup()
    store.add({"belief_id": "b001", "text": "T1", "confidence": 0.8,
               "status": "confirmed", "created_at": "2026-08-19T21:00:00", "tags": []})
    store.add({"belief_id": "b002", "text": "T2", "confidence": 0.8,
               "status": "pending", "created_at": "2026-08-19T21:00:00", "tags": []})
    confirmed = store.list_all(status="confirmed")
    assert len(confirmed) == 1
    assert confirmed[0]["belief_id"] == "b001"
    teardown()


def test_update_and_delete():
    store = setup()
    store.add({"belief_id": "b001", "text": "Old", "confidence": 0.5,
               "status": "pending", "created_at": "2026-08-19T21:00:00", "tags": []})
    assert store.update("b001", {"text": "New", "confidence": 0.9})
    b = store.get("b001")
    assert b["text"] == "New"
    assert b["confidence"] == 0.9
    assert "updated_at" in b
    assert store.delete("b001")
    assert store.get("b001") is None
    teardown()


def test_missing_required_fields():
    store = setup()
    ok, reason = store.add({"belief_id": "b001"})
    assert not ok
    assert "Missing required fields" in reason
    teardown()


def test_corrupted_file_loaded_empty():
    with open(STORE_PATH, "w", encoding="utf-8") as f:
        f.write("{invalid json}")
    store = BeliefStore(store_path=STORE_PATH)
    assert store.beliefs == []
    teardown()


if __name__ == "__main__":
    test_add_and_get(); print("PASS test_add_and_get")
    test_conflict_detection(); print("PASS test_conflict_detection")
    test_get_relevant(); print("PASS test_get_relevant")
    test_list_by_status(); print("PASS test_list_by_status")
    test_update_and_delete(); print("PASS test_update_and_delete")
    test_missing_required_fields(); print("PASS test_missing_required_fields")
    test_corrupted_file_loaded_empty(); print("PASS test_corrupted_file_loaded_empty")
    print("\nDay8 test_belief_store.py ALL PASSED")
