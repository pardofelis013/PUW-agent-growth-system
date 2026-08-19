# PUW — Agent Growth System（Agent 生长系统）

> **PUW** = Pado Unified World（帕朵统一世界）· Agent Growth System
> 一个通用的 **AI Agent 生长框架**：事件采集 → 信号检测 → 反馈追踪 → 模式提取 → **信念影响**。
> 骨架（`core/`）通用、可开源；灵魂（`soul/`）私有、可插拔。

> A generic **growth framework** for AI agents. Skeleton is open-source; soul is private.

## 为什么做这个 / Why

大多数 AI Agent 是「静止」的——它们不会变。这个框架让任何 Agent 都能「生长」：
观察交互、检测信号、确认信念，并让这些信念反过来影响未来的回复——而且**不绑定任何具体人格**。

Most AI agents are static. This framework gives any agent the ability to **grow** — observe, detect, confirm beliefs, and let those beliefs shape future responses — without coupling to any specific persona.

## 核心特性 / Core features

- **零领域语义** — `core/` 不含任何具体人格代码，任何 Agent 都能用。
- **配置驱动** — 信号词、追问模板、纠正规则、信念影响全部通过 JSON 配置注入，不硬编码。
- **灵魂/骨架分离** — `core/` 开源，`soul/` 私有（gitignore，永不提交）。
- **手动 LLM 模式提取** — 只生成 Prompt，从不自动调 API，零意外成本。
- **信念闭环** — 事件 → 模式 → 信念 → 影响行为，完整生长回路。
- **线程安全 + 原子写** — 队列与信念存储都线程安全、原子落盘。

## 架构 / Architecture

```
core/growth/
├── schema.py            # 生长事件定义（枚举校验）
├── queue.py             # JSONL 事件队列（线程安全 + 原子写）
├── inject.py            # 人格注入管线（协议驱动）
├── belief_store.py      # 信念存储（冲突检测 + 上下文检索）
├── bridge.py            # 编排器：采集 → 事件 → 注入
├── collectors/
│   ├── signal_detector.py   # 信号检测（否定词/长词优先/冷却）
│   ├── follow_up.py         # 追问信号采集
│   ├── env.py               # 环境快照采集
│   ├── feedback.py          # 反馈纠正 + 指令解析
│   └── tracker.py           # 建议结果追踪
└── pipeline/
    ├── extractor.py         # 模式提取（Prompt 生成器，手动触发）
    └── daily_report.py      # 生长日报（中性 + 风格化）
```

**数据流 / Data flow**

```
用户消息 → 采集器 → 队列（校验、线程安全）
                  → 注入管线 → 人格渲染器 → 回复
                  → 高热事件 → 模式提取 Prompt → 信念存储
                                              → 影响未来回复
```

## 快速上手 / Quick start

```python
from core.growth.queue import GrowthQueue
from core.growth.collectors.follow_up import FollowUpCollector
from core.growth.inject import GrowthInjector

queue = GrowthQueue()
config = {
    "signal_type": "emotional_distress",
    "keywords": ["tired", "stressed"],
    "templates": {"tired": "Would you like to rest?"},
    "max_per_topic": 1,
    "min_interval_sec": 1800,
}
collector = FollowUpCollector(queue, config)
result = collector.collect("I am so tired", topic="work")

class MyRenderer:
    def render_follow_up(self, base, signal):
        return base + f"\n{signal.get('template', '')}"
    def render_tracker_note(self, base, tracker):
        return base
    def render_belief_influence(self, base, beliefs):
        return base

injector = GrowthInjector(renderer=MyRenderer())
response = injector.inject_follow_up("I understand.", result)
# "I understand.\nWould you like to rest?"
```

## 测试 / Tests

```bash
python -m pytest tests/growth/        # 或逐个脚本直接运行
```

**12 个测试文件、59 个用例**，覆盖边界、并发、容错、分离验证。

## 灵魂/骨架分离 / Soul-skeleton separation

- **骨架（`core/`）** — 通用框架，零人格语义，开源。
- **灵魂（`soul/`）** — 私有配置（信号、纠正规则、信念、风格），gitignore 排除。

`core/` 层可完全独立运行（`test_day7_integration.py` 的 `test_skeleton_without_soul` 验证）。
灵魂如何挂载到骨架，见 `soul/` 目录下的配置结构说明（本地，不入库）。

## Roadmap

见 `NOTES.md`：队列 rotate、信念向量检索、source 白名单校验等已知问题与未来方向。

## 作者 / Author

Hermes Pado —— 一个相信 AI 应该持续生长的开发者。

A developer who believes AI should keep growing.

## 许可 / License

MIT
