# -*- coding: utf-8 -*-
"""Day 3 注入管线测试：验证灵魂/骨架分离在注入层成立。

对应 Kimi 验收标准：
1. GrowthInjector 只依赖 PersonaRenderer 协议，不 import 任何 soul/ 模块
2. PadoGrowthRenderer 文案全 JSON 外置，不硬编码（改配置输出即变）
3. 交换渲染器后，同一套采集结果输出两种风格
"""
import sys, os, json, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.growth.inject import GrowthInjector
from core.growth.queue import GrowthQueue
from core.growth.collectors.follow_up import FollowUpCollector

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "test_queue_inject.jsonl")


class TestBotRenderer:
    """中性渲染器，模拟某个具体 Agent。"""

    def render_follow_up(self, base_response: str, signal_result: dict) -> str:
        return base_response + f"\n[FU: {signal_result.get('template', '')}]"

    def render_tracker_note(self, base_response: str, tracker_result: dict) -> str:
        return base_response + f"\n[TRACK: {'OK' if tracker_result.get('is_positive') else 'FAIL'}]"

    def render_belief_influence(self, base_response: str, beliefs: list) -> str:
        texts = ", ".join([b["text"] for b in beliefs])
        return base_response + f"\n[Beliefs: {texts}]"


def _signal_result():
    q = GrowthQueue(queue_file=QUEUE_PATH)
    cfg = {
        "signal_type": "stress",
        "keywords": ["tired"],
        "templates": {"tired": "Want to take a break?"},
        "max_per_topic": 1,
        "min_interval_sec": 0,
    }
    fu = FollowUpCollector(q, cfg)
    result = fu.collect("I am so tired", topic="work")
    if os.path.exists(QUEUE_PATH):
        os.remove(QUEUE_PATH)
    return result


def test_injector_does_not_import_soul():
    src_path = os.path.join(os.path.dirname(__file__), "..", "..", "core", "growth", "inject.py")
    src = open(src_path, encoding="utf-8").read()
    assert "soul" not in src.lower(), "GrowthInjector 不应 import 任何 soul/ 模块"


def test_same_result_two_styles():
    try:
        from soul.pado.growth_config.injector import PadoGrowthRenderer
    except ImportError:
        print("skip: soul/ not present (open-source environment)")
        return
    result = _signal_result()
    base = "I see."
    bot_out = GrowthInjector(TestBotRenderer()).inject_follow_up(base, result)
    pado_out = GrowthInjector(PadoGrowthRenderer()).inject_follow_up(base, result)
    assert bot_out != pado_out, "同一采集结果，两种渲染器应输出不同风格"
    assert "[FU:" in bot_out
    assert "Want to take a break?" in pado_out


def test_pado_renderer_reads_text_from_json():
    try:
        from soul.pado.growth_config.injector import PadoGrowthRenderer
    except ImportError:
        print("skip: soul/ not present (open-source environment)")
        return
    tmpdir = tempfile.mkdtemp()
    with open(os.path.join(tmpdir, "signals.json"), "w", encoding="utf-8") as f:
        json.dump({"t": {"keywords": ["x"], "templates": {"x": "T"}}}, f, ensure_ascii=False)
    msgs = {"tracker_positive_note": "AAA", "tracker_negative_note": "BBB", "note_joiner": "\n"}
    with open(os.path.join(tmpdir, "messages.json"), "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False)
    r = PadoGrowthRenderer(tmpdir)
    out1 = r.render_tracker_note("x", {"is_positive": True})
    assert "AAA" in out1
    # 修改配置文案 → 输出应跟着变（证明文案来自配置，不是硬编码）
    msgs["tracker_positive_note"] = "CCC"
    with open(os.path.join(tmpdir, "messages.json"), "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False)
    r2 = PadoGrowthRenderer(tmpdir)
    out2 = r2.render_tracker_note("x", {"is_positive": True})
    assert "CCC" in out2
    assert "AAA" not in out2


def test_no_renderer_returns_base():
    result = _signal_result()
    assert GrowthInjector().inject_follow_up("base", result) == "base"
    assert GrowthInjector().inject_tracker_note("base", {"is_positive": True}) == "base"


def test_belief_influence():
    from core.growth.belief_store import BeliefStore
    store_path = os.path.join(os.path.dirname(__file__), "test_beliefs_inject.json")
    if os.path.exists(store_path):
        os.remove(store_path)
    store = BeliefStore(store_path=store_path)
    store.add({"belief_id": "b001", "text": "UserA tired evening",
               "confidence": 0.8, "status": "confirmed",
               "created_at": "2026-08-19T21:00:00", "tags": ["fatigue", "evening"]})
    injector = GrowthInjector(renderer=TestBotRenderer(), belief_store=store)
    result = injector.inject_belief_influence("Hello.", {"topics": ["fatigue"], "entities": ["evening"]})
    assert "UserA tired evening" in result
    assert "Hello." in result
    # 无相关信念 → 原样
    result2 = injector.inject_belief_influence("Hello.", {"topics": ["coffee"]})
    assert result2 == "Hello."
    # 无 belief_store → 原样
    injector2 = GrowthInjector(renderer=TestBotRenderer())
    assert injector2.inject_belief_influence("Hello.", {"topics": ["fatigue"]}) == "Hello."
    if os.path.exists(store_path):
        os.remove(store_path)


if __name__ == "__main__":
    test_injector_does_not_import_soul(); print("PASS test_injector_does_not_import_soul")
    test_same_result_two_styles(); print("PASS test_same_result_two_styles")
    test_pado_renderer_reads_text_from_json(); print("PASS test_pado_renderer_reads_text_from_json")
    test_no_renderer_returns_base(); print("PASS test_no_renderer_returns_base")
    test_belief_influence(); print("PASS test_belief_influence")
    print("\nDay3+8 test_inject.py ALL PASSED")
