# Roadmap & Known Issues

> 评审意见与实现中发现的已知问题，按优先级整理为 Roadmap。
> 当前阶段**无需处理**，记录备用，后续按需启用。

## 优先级 Roadmap

| 优先级 | 项 | 说明 | 计划时机 |
|---|---|---|---|
| 高 | queue 文件 rotate/archive | JSONL 追加写长期膨胀，日报/分析读全量时感受性能 | 按需 |
| 高 | 信念向量检索 | `get_relevant` 从关键词匹配升级为向量相似度（本地模型，零 API 成本） | 按需 |
| 中 | source 枚举白名单 + warn | 灵魂配置扩展自定义 source 时不必改骨架枚举 | 需要扩展时 |
| 中 | tracker pending 持久化 | 内存态进程重启丢失 | 接线后 |
| 中 | 信号语义理解 | 关键词级 → 语义级（本地小模型情绪/意图分类） | 长期 |
| 低 | negations 信号降级 | 「我不累但是烦」场景：否定词不跳过而降级 | 长期 |
| 低 | context_conditions 渲染层生效 | rules.json 的 time_of_day 等条件目前未在渲染层判断 | 需要精确条件时 |

## 详细说明

1. **source 枚举校验 vs 灵魂配置扩展**
   schema 对 source 严格枚举校验（user/agent/env/system）。未来灵魂配置若需自定义 source
   （如 "wechat"），需同步改枚举。建议升级为「已知值 + 自定义值 warn」或灵魂白名单声明。

2. **queue 文件膨胀**
   JSONL 追加写，不清理会无限增长。建议未来加 `rotate(max_size_mb=10)` 或
   `archive_processed()` 方法，周期触发。

3. **negations 与 templates 的耦合**
   否定词目前「直接跳过」信号。未来「我不累，但是有点烦」这类场景可能需要
   「信号降级」（保留检测但降低优先级/换模板）而非直接跳过。

4. **rules.json 的 context_conditions 未在渲染层生效（Day 9 发现）**
   `render_belief_influence(base_response, beliefs)` 只接收信念列表、不接收 context，
   因此 rules 里的 `time_of_day` 等条件字段声明了但未判断；当前靠 `get_relevant`
   的 context 打分间接筛选。未来如需精确条件判断，需把 context 传入渲染器或调整协议签名。

5. **tracker pending 是内存态**
   进程重启后 pending 列表丢失。接线时需一并持久化（与 Day 10 桥接集成）。

6. **信号检测仍是关键词级**
   已加否定词/长词优先，但非真语义理解。长期可接本地小模型做情绪/意图分类。
