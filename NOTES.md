# 已知问题与未来方向（Kimi 2026-08-19 评审意见）

> 以下为 Day 3-7 推进时可能遇到的坑，当前阶段**无需处理**，记录备用。

1. **source 枚举校验 vs 灵魂配置扩展**
   schema 对 source 严格枚举校验（user/agent/env/system）。未来灵魂配置若需自定义 source
   （如 "wechat"），需同步改枚举。建议升级为「已知值 + 自定义值 warn」或灵魂白名单声明。

2. **queue 文件膨胀**
   JSONL 追加写，不清理会无限增长。建议未来加 `rotate(max_size_mb=10)` 或
   `archive_processed()` 方法，周期触发。Day 6-7 日报/分析流水线读全量文件时会感受性能。

3. **negations 与 templates 的耦合**
   否定词目前「直接跳过」信号。未来「我不累，但是有点烦」这类场景可能需要
   「信号降级」（保留检测但降低优先级/换模板）而非直接跳过。

4. **rules.json 的 context_conditions 未在渲染层生效（Day 9 发现）**
   `render_belief_influence(base_response, beliefs)` 只接收信念列表、不接收 context，
   因此 rules 里的 `time_of_day` 等条件字段声明了但未判断；当前靠 `get_relevant`
   的 context 打分间接筛选。未来如需精确条件判断，需把 context 传入渲染器或调整协议签名。
