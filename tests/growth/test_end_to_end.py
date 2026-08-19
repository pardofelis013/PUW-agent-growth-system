# -*- coding: utf-8 -*-
"""端到端验证：模拟一次完整的生长闭环。

数据流：事件采集 → 模式提取 → 信念确认 → 影响回复。
此测试不依赖灵魂（soul/），完全中性，可在开源环境（无 soul/）运行。
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.queue import GrowthQueue
from core.growth.belief_store import BeliefStore
from core.growth.collectors.env import EnvCollector
from core.growth.collectors.follow_up import FollowUpCollector
from core.growth.pipeline.extractor import PatternExtractor
from core.growth.inject import GrowthInjector

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_e2e.jsonl")
STORE_PATH = os.path.join(os.path.dirname(__file__), "test_beliefs_e2e.json")


class TestBotRenderer:
    """中性渲染器。"""

    def render_follow_up(self, base_response, signal_result):
        return base_response + f"\n[FU: {signal_result.get('template', '')}]"

    def render_tracker_note(self, base_response, tracker_result):
        return base_response

    def render_belief_influence(self, base_response, beliefs):
        texts = ", ".join(b["text"] for b in beliefs)
        return base_response + f"\n[Beliefs: {texts}]"


def _clean():
    for p in [QUEUE_PATH, STORE_PATH]:
        if os.path.exists(p):
            os.remove(p)


def test_full_growth_loop():
    """完整闭环：采集 → 提取 → 确认 → 影响。"""
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    store = BeliefStore(store_path=STORE_PATH)

    # 1. 事件采集：环境快照 + 多次疲劳信号（高热）
    env = EnvCollector(q)
    env.collect(session_duration_min=30, response_latency_sec=5)
    fu = FollowUpCollector(q, {
        "signal_type": "fatigue",
        "keywords": ["tired", "exhausted"],
        "templates": {"tired": "Take a break?", "exhausted": "Rest now?"},
        "max_per_topic": 10,
        "min_interval_sec": 0,
    })
    for i in range(6):
        fu.collect(f"UserA says tired message {i}", topic="work")
    events = q.read_all()
    assert any(e.event_type == "env_snapshot" for e in events)
    assert sum(1 for e in events if e.event_type == "signal_detected") == 6

    # 2. 模式提取：高热事件 → Prompt（含疲劳模式线索）
    extractor = PatternExtractor(q)
    result = extractor.prepare_extraction(min_heat=0.5)
    assert result["should_run"] is True
    assert "tired" in result["prompt"]
    assert "Analyze the following" in result["prompt"]

    # 3. 信念确认：模式解析结果 → 存入信念库（confirmed）
    ok, reason = store.add({
        "belief_id": "e2e_001",
        "text": "UserA shows fatigue in work topics",
        "confidence": 0.8,
        "status": "confirmed",
        "created_at": "2026-08-19T22:00:00",
        "tags": ["fatigue", "work"],
    })
    assert ok, reason

    # 4. 影响回复：相关上下文命中信念 → 注入
    injector = GrowthInjector(renderer=TestBotRenderer(), belief_store=store)
    response = injector.inject_belief_influence(
        "Understood.", {"topics": ["fatigue"], "entities": ["work"]}
    )
    assert "UserA shows fatigue in work topics" in response
    # 无关上下文 → 不变
    response2 = injector.inject_belief_influence("OK.", {"topics": ["sports"]})
    assert response2 == "OK."

    _clean()
    print("Step 14.1 passed: full growth loop (collect -> extract -> confirm -> influence)")


def test_end_to_end_zero_semantics():
    """端到端全程数据零专属语义。"""
    _clean()
    q = GrowthQueue(queue_file=QUEUE_PATH)
    env = EnvCollector(q)
    env.collect()
    fu = FollowUpCollector(q, {
        "keywords": ["tired"], "templates": {"tired": "Rest?"},
        "max_per_topic": 1, "min_interval_sec": 0,
    })
    fu.collect("UserA is tired", topic="work")
    dump = "\n".join(str(e.to_dict()) for e in q.read_all())
    for word in ["帕朵", "主人", "pado", "hermes", "owner"]:
        assert word not in dump.lower(), f"Forbidden word {word!r} leaked in e2e data!"
    _clean()
    print("Step 14.2 passed: end-to-end data is zero-semantics")


if __name__ == "__main__":
    test_full_growth_loop()
    test_end_to_end_zero_semantics()
    print("\nDay 14 ALL TESTS PASSED — growth loop verified end to end")
