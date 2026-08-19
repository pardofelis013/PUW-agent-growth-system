# -*- coding: utf-8 -*-
"""手动触发模式提取。不自动调用 LLM，只打印 Prompt 供复制到 Kimi/ChatGPT。"""
from core.growth.queue import GrowthQueue
from core.growth.pipeline.extractor import PatternExtractor


def main():
    q = GrowthQueue()
    extractor = PatternExtractor(q)
    result = extractor.prepare_extraction(hours=24, min_heat=0.5)
    if not result["should_run"]:
        print(f"Skip: {result['reason']}")
    else:
        print(f"Events selected: {result['event_count']}")
        print(f"Estimated input tokens: {result['estimated_input_tokens']}")
        print("\n" + "=" * 50)
        print("PROMPT (copy this to your LLM):")
        print("=" * 50)
        print(result["prompt"])
        print("\n" + "=" * 50)
        print("INSTRUCTION: Paste the LLM response to parse via extractor.parse_output()")


if __name__ == "__main__":
    main()
