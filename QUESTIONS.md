# QUESTIONS

以下事项未裁决，编码 AI 遇到必须输出 BLOCKED，不得自行补全：

1. `state_hash` 是否加域前缀 `DFLANG/state/v1\n`？
2. `state_hash` 是否绑定 `ir_canonical_hash` / 槽位布局 / tick？
3. “同态即同哈希”是否成立，还是必须含图身份/版本？
4. `fired_nodes` 索引上界由 `StateStore` 还是图对象暴露？
5. 多 NPC / 多实例的 `StateStore` 与 `state_hash` 是每实例独立，还是全局稳定拼接？
6. 连续向量 `NeuroState` 的维度、定点/浮点双轨与量化后行为差分标准。
7. 表层 DSL 宏展开如何统一降级到核心 IR，且不改 M0 哈希链。