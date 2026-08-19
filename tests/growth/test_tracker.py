# -*- coding: utf-8 -*-
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.queue import GrowthQueue
from core.growth.collectors.tracker import ResultTracker

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_day5.jsonl")


def _clean():
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)


def _make_tracker():
    det_config = {
        "positive_keywords": ["喝了", "做了"],
        "negative_keywords": ["没", "忘了"],
        "min_wait_sec": 0,
        "max_wait_sec": 7200,
    }
    q = GrowthQueue(queue_file=QUEUE_PATH)
    return q, ResultTracker(q, detection_config=det_config)


def test_positive():
    _clean()
    q, tracker = _make_tracker()
    tracker.register_advice("记得多喝水", "drink", "conv_001")
    tracker.pending[0]["timestamp"] = time.time() - 31 * 60
    result = tracker.check_response("喝了，谢谢", "conv_001")
    assert result is not None and result["is_positive"] is True
    events = q.read_unprocessed()
    tracked = [e for e in events if e.event_type == "advice_tracked"]
    assert len(tracked) == 1
    assert tracked[0].emotional_valence == 2
    assert tracked[0].context["is_positive"] is True
    _clean()


def test_negative():
    _clean()
    q, tracker = _make_tracker()
    tracker.register_advice("记得睡觉", "rest", "conv_002")
    tracker.pending[0]["timestamp"] = time.time() - 31 * 60
    result = tracker.check_response("还没，不困", "conv_002")
    assert result is not None and result["is_positive"] is False
    _clean()


def test_wrong_conv_not_matched():
    _clean()
    q, tracker = _make_tracker()
    tracker.register_advice("记得多喝水", "drink", "conv_001")
    tracker.pending[0]["timestamp"] = time.time() - 31 * 60
    # 另一会话的消息不应结算 conv_001 的建议
    assert tracker.check_response("喝了", "conv_999") is None
    _clean()


def test_wait_window():
    _clean()
    q, tracker = _make_tracker()
    tracker.register_advice("记得多喝水", "drink", "conv_003")
    # 太早：刚注册 10 秒（min_wait_sec=0 时例外；用真实窗口测试）
    tr2 = ResultTracker(q, detection_config={
        "positive_keywords": ["喝了"], "negative_keywords": ["没"],
        "min_wait_sec": 1800, "max_wait_sec": 7200,
    })
    tr2.register_advice("记得多喝水", "drink", "conv_003")
    assert tr2.check_response("喝了", "conv_003") is None  # 等待窗口内，太早
    # 太晚：超过 max_wait
    tr2.pending[0]["timestamp"] = time.time() - 8000
    assert tr2.check_response("喝了", "conv_003") is None  # 超时
    _clean()


def test_cleanup():
    _clean()
    q, tracker = _make_tracker()
    tracker.register_advice("a", "drink", "c1")
    tracker.register_advice("b", "rest", "c2")
    tracker.pending[0]["timestamp"] = time.time() - 8000  # 过期
    assert tracker.cleanup() == 1
    assert len(tracker.pending) == 1
    _clean()


def test_register_returns_uuid_tracker_id():
    _clean()
    q, tracker = _make_tracker()
    tid1 = tracker.register_advice("a", "drink", "c1")
    tid2 = tracker.register_advice("b", "rest", "c2")
    assert tid1 != tid2 and tid1.startswith("tracker_")
    _clean()


if __name__ == "__main__":
    test_positive(); print("PASS test_positive")
    test_negative(); print("PASS test_negative")
    test_wrong_conv_not_matched(); print("PASS test_wrong_conv_not_matched")
    test_wait_window(); print("PASS test_wait_window")
    test_cleanup(); print("PASS test_cleanup")
    test_register_returns_uuid_tracker_id(); print("PASS test_register_returns_uuid_tracker_id")
    print("\nDay5 test_tracker.py ALL PASSED")
