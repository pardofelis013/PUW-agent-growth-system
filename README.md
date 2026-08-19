# pado-unified-world

> 通用 **Agent 生长系统** 骨架 —— 灵魂/骨架分离架构的工程实践。

一个让 AI Agent「会学习、会进化」的可复用框架。核心设计：**骨架（core/）通用可开源，灵魂（soul/）私有可插拔**。

## 一句话

任何 Agent 系统接入本骨架后，即可获得「事件采集 → 信号检测 → 反馈追踪 → 模式提取」的完整生长能力；具体的「人格 / 口吻 / 业务规则」通过 soul/ 层配置注入，骨架不包含任何业务语义。

## 核心亮点

| 特性 | 说明 |
|---|---|
| **零语义骨架** | core/ 全部用 user / agent / env / system 中性命名，无任何特定人格残留 |
| **配置外置** | 情感信号词、纠正规则、指令前缀、建议类型全部在 soul/ 的 JSON 里，改配置不改代码 |
| **采集/渲染分离** | 采集器只写队列不改回复；回复渲染由注入管线（inject）走灵魂渲染器 |
| **零自动 LLM 成本** | 模式提取只生成 Prompt，手动触发，不自动调用任何 LLM API |
| **可独立运行** | core/ 不依赖 soul/ 也能完整跑通（Day 7 强制验证） |

## 架构

```
pado-unified-world/
├── core/                    # 【骨架】通用、可开源、离了任何具体人格也成立
│   └── growth/
│       ├── schema.py        #   通用生长事件定义（零语义）
│       ├── queue.py         #   通用 JSONL 事件队列（原子写）
│       ├── inject.py        #   灵魂注入管线接口（骨架只定义接口）
│       ├── collectors/      #   采集器：只写队列，不改回复
│       │   ├── signal_detector.py   # 信号检测（配置驱动，冷却按 topic）
│       │   ├── follow_up.py         # 追问信号采集
│       │   ├── env.py               # 环境感知采集
│       │   ├── feedback.py          # 反馈/纠正 + 指令解析
│       │   └── tracker.py           # 建议结果追踪
│       └── pipeline/
│           └── extractor.py #   模式提取器（只生成 Prompt，手动触发）
├── soul/                    # 【灵魂】私有，.gitignore 排除，永不推送
│   └── pado/
│       ├── growth_config/   #   帕朵专属配置（signals/correction/commands/advice）
│       │   └── injector.py  #   帕朵回复渲染实现（灵魂层）
│       └── persona/         #   人格权威源（已有资产）
├── tests/growth/            # 中性测试（不用任何具体人格名词）
├── run_extraction_manual.py # 手动触发模式提取
└── verify_pado_soul.py      # 灵魂层加载验证（本地，不提交）
```

## 快速开始

```bash
# 跑全部中性测试（验证骨架独立可用，共 9 个文件 / 43 个用例）
python tests/growth/test_queue.py
python tests/growth/test_signal_detector.py
python tests/growth/test_follow_up.py
python tests/growth/test_inject.py
python tests/growth/test_env.py
python tests/growth/test_feedback.py
python tests/growth/test_tracker.py
python tests/growth/test_extractor.py
python tests/growth/test_day7_integration.py

# 验证灵魂层能正确挂载到骨架（需 soul/ 存在）
python verify_pado_soul.py
```

## 生长事件流（数据如何流动）

```
用户消息 → 采集器（signal/follow_up/env/feedback/tracker）→ 事件入队（queue.jsonl）
                                              ↓
                              高热事件筛选 → 模式提取 Prompt（手动触发）→ 模式库
                                              ↓
                              信号命中 → 注入管线 → 灵魂渲染器 → 回复文本
```

## 设计原则

1. **内容与逻辑分离**：内容（人格/记忆/规则）进 soul/，逻辑（检测/队列/调度）进 core/
2. **离了具体人格仍成立**：core/ 任何 Agent 都能用，soul/ 是第一个实例
3. **骨架开源 ≠ 灵魂开源**：别人拿到骨架是「空容器」，灵魂永远私有
4. **验收驱动**：每个模块有独立验收脚本，通过才推进

## License

待定（开源许可由维护者决定）
