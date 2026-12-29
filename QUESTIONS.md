# QUESTIONS

未裁决项，编码 AI 遇到必须输出 BLOCKED：

1. state_hash 是否加域前缀 `DFLANG/state/v1\n`？
2. state_hash 是否绑定 ir_canonical_hash / 槽布局 / tick？
3. 同态是否必须同哈希？
4. fired_nodes 索引上界由 StateStore 还是图暴露？
5. 多 NPC 多实例 state_hash 独立还是全局拼接？