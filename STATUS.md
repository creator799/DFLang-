# STATUS

SPEC_VERSION: M0
HANDOFF_REV: H0001
CURRENT_TASK: T0001.v1
CURRENT_DECISION: D001.v1
LAST_COMMIT: 16690160dd10ff91a45562ae7c27565a5fededf8

当前阶段：M0 收口前 P0/P1 清理

已完成签收：
- ir/yaml_min.py
- ir/canon.py
- ir/graph.py
- kernel/errors.py
- kernel/num_fixed.py
- kernel/trace_fmt.py
- kernel/state.py（已上传修复版，待回归验证）
- tests/golden/test_fixed_point.py
- test_hash_vectors.py
- test_state_hash.py
- test_hysteresis.py

待修：
1. state.py 三条 P1
2. state_hash 域/图绑定待裁决
3. fired_nodes 索引上界校验
4. tick106 fixture 拆分
5. kernel/executor.py、run_m0.py 等待做

注意：tick 1/105/106 锚点目前是合成 fixture；1000 tick 数据是规划期望，executor 实跑前必须标 PENDING-RUN。