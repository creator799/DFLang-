# NEXT_TASK

SPEC_VERSION: M0
HANDOFF_REV: H0001
TASK_VERSION: T0001.v1
BASE_COMMIT: 16690160dd10ff91a45562ae7c27565a5fededf8
STATUS: READY

## GOAL
本轮只做 M0 收口前的 P0/P1：
1. 修 `kernel/state.py` 三条 P1：
   - read() 返回拷贝，不得暴露活引用
   - write() 两阶段：先全量校验，再统一写入
   - 未知 kind 必须白名单报错
2. 拆分 tick106 fixture：
   - StateStore 原子性测试
   - executor 级反馈边独立贡献测试
3. 未实跑前不得预填 PENDING-RUN 的 golden/trace_hash/checkpoint。

## MUST_READ
- `STATUS.md`
- `QUESTIONS.md`
- `kernel/state.py`
- `tests/golden/test_state_hash.py`
- `DECISIONS/D001-state.v1.md` 的「决定」段

## FORBIDDEN
- 不得自行裁决 state_hash 域前缀/图绑定
- 不得新增 node.kind / edge 属性 / trace 记录 / rule_id
- 不得改安全底座、契约上界、哈希链格式
- 不得读 `handoff/archive/` 旧任务
- 行尾严格 LF；无浮点/随机/墙钟

## ACCEPTANCE
- read 返回值被外部修改不影响 StateStore 的测试
- 非法 refractory 写入失败不得部分写入的测试
- 未知 kind 结构化报错的测试

## 回复要求
回复开头必须写：
READ: SPEC=M0, HANDOFF=H0001, TASK=T0001.v1, BASE=<hash>
版本不匹配或遇到未裁决项：输出 BLOCKED，不得自定语义。