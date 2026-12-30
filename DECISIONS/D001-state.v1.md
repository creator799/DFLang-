# D001: state.py P1 与 tick106 fixture 拆分

DECISION_VERSION: D001.v1
SPEC_VERSION: M0
STATUS: ACCEPTED
SUPERSEDES: none
SUPERSEDED_BY: none

## 决定
1. `kernel/state.py` 三条 P1 先修，不改变现有槽位编码格式：
   - `read()` 返回拷贝，不得暴露活引用
   - `write()` 两阶段：先全量校验，再统一写入
   - 未知 kind 必须白名单报错
2. tick106 fixture 拆成：
   - StateStore 原子性测试
   - executor 级反馈边独立贡献测试
3. `state_hash` 是否加 `DFLANG/state/v1\n` 域前缀、是否绑定 `ir_canonical_hash` / 槽布局 / tick：
   当前保持 PENDING-DECISION，编码 AI 不得实现。

## 影响文件
- `kernel/state.py`
- `tests/golden/test_state_hash.py`
- 后续 `tests/golden/test_m0_run.py`

## 禁止项
D002 裁决前，不得修改 `state_hash` 算法或预填 m0 golden。