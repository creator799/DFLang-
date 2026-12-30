from __future__ import annotations

import hashlib
import unittest

from kernel.state import StateError, StateStore


def make_three_node_fixture() -> StateStore:
    # 对应 m0 锚点图身份：[hys=4, n_threat=5, sens_threat=6]
    # 槽位顺序按节点索引升序：hys(1+4B) + n_threat(4+4B) + sens_threat(4B) = 17B
    return StateStore([
        ("hys", "hysteresis", 4),
        ("n_threat", "neuron", 5),
        ("sens_threat", "sensor_channel", 6),
    ])


class TestStateHashM0(unittest.TestCase):
    def test_tick1_empty_three_node_fixture_hash(self) -> None:
        st = make_three_node_fixture()
        raw = st.to_bytes()
        self.assertEqual(raw, b"\x00" * 17)
        # 当前 M0 裸 sha256(snapshot) 口径；域前缀/图绑定仍为 PENDING-DECISION
        expected = hashlib.sha256(b"\x00" * 17).hexdigest()
        self.assertEqual(st.state_hash(), expected)

    def test_slot_layout_total_size_is_17_bytes(self) -> None:
        st = make_three_node_fixture()
        self.assertEqual(len(st.to_bytes()), 17)

    def test_read_returns_copy_not_live_reference(self) -> None:
        st = make_three_node_fixture()
        snap = st.read("n_threat")
        snap["v"] = 123456
        snap["refractory"] = 9
        self.assertEqual(st.read("n_threat"), {"v": 0, "refractory": 0})

    def test_write_is_atomic_when_second_slot_invalid(self) -> None:
        # 复现 tick106 fixture 之前的非原子写入问题：
        # v 合法但 refractory 非法时，不得留下 v=52428 的部分写入
        st = make_three_node_fixture()
        with self.assertRaises(StateError) as cm:
            st.write("n_threat", {"v": 52428, "refractory": -1})
        self.assertEqual(cm.exception.rule_id, "STATE_RANGE_ERROR")
        self.assertEqual(st.read("n_threat"), {"v": 0, "refractory": 0})

    def test_write_rejects_float_without_int_truncation(self) -> None:
        st = make_three_node_fixture()
        with self.assertRaises(StateError) as cm:
            st.write("n_threat", {"v": 1.5})
        self.assertEqual(cm.exception.rule_id, "STATE_TYPE_ERROR")
        self.assertEqual(st.read("n_threat")["v"], 0)

    def test_unknown_kind_is_rejected_by_whitelist(self) -> None:
        with self.assertRaises(StateError) as cm:
            StateStore([("bad_node", "unknown_kind", 0)])
        self.assertEqual(cm.exception.rule_id, "STATE_UNKNOWN_KIND")

    def test_tick106_state_store_update_committed(self) -> None:
        st = make_three_node_fixture()
        st.write("n_threat", {"v": 52428, "refractory": 0})
        self.assertEqual(st.read("n_threat"), {"v": 52428, "refractory": 0})
        # 注意：这里仅验证 StateStore 原子更新；
        # executor 级“双 delay 边独立贡献”测试待 kernel/executor.py 实现后再补。

    def test_unknown_slot_rejected(self) -> None:
        st = make_three_node_fixture()
        with self.assertRaises(StateError) as cm:
            st.write("n_threat", {"bogus": 1})
        self.assertEqual(cm.exception.rule_id, "STATE_UNKNOWN_SLOT")
        self.assertEqual(st.read("n_threat"), {"v": 0, "refractory": 0})

    def test_write_args_mapping_and_kwargs_conflict(self) -> None:
        st = make_three_node_fixture()
        with self.assertRaises(StateError) as cm:
            st.write("n_threat", {"v": 1}, refractory=0)
        self.assertEqual(cm.exception.rule_id, "STATE_WRITE_ARGS")
        self.assertEqual(st.read("n_threat"), {"v": 0, "refractory": 0})

    def test_write_kwargs_path(self) -> None:
        st = make_three_node_fixture()
        st.write("n_threat", v=7, refractory=2)
        self.assertEqual(st.read("n_threat"), {"v": 7, "refractory": 2})

    def test_node_id_pattern_rejected(self) -> None:
        for bad_id in ("Bad", "1abc", "a" * 33, "a-b"):
            with self.assertRaises(StateError) as cm:
                StateStore([(bad_id, "neuron", 0)])
            self.assertEqual(cm.exception.rule_id, "STATE_NODE_ID", bad_id)

    def test_duplicate_node_and_index_rejected(self) -> None:
        with self.assertRaises(StateError) as cm:
            StateStore([("n0", "neuron", 0), ("n0", "neuron", 1)])
        self.assertEqual(cm.exception.rule_id, "STATE_DUPLICATE_NODE")
        with self.assertRaises(StateError) as cm:
            StateStore([("n0", "neuron", 0), ("n1", "neuron", 0)])
        self.assertEqual(cm.exception.rule_id, "STATE_DUPLICATE_INDEX")

    def test_index_range_rejected(self) -> None:
        for bad_idx in (-1, (1 << 31)):
            with self.assertRaises(StateError) as cm:
                StateStore([("n0", "neuron", bad_idx)])
            self.assertEqual(cm.exception.rule_id, "STATE_INDEX_RANGE", bad_idx)

    def test_hysteresis_state_u8_range(self) -> None:
        st = make_three_node_fixture()
        with self.assertRaises(StateError) as cm:
            st.write("hys", {"state": 256})
        self.assertEqual(cm.exception.rule_id, "STATE_RANGE_ERROR")
        self.assertEqual(st.read("hys")["state"], 0)

    def test_read_unknown_node_rejected(self) -> None:
        st = make_three_node_fixture()
        with self.assertRaises(StateError) as cm:
            st.read("no_such_node")
        self.assertEqual(cm.exception.rule_id, "STATE_UNKNOWN_NODE")

    def test_to_bytes_deterministic_under_index_order(self) -> None:
        specs_a = [("hys", "hysteresis", 4), ("n_threat", "neuron", 5),
                   ("sens_threat", "sensor_channel", 6)]
        specs_b = list(reversed(specs_a))
        st_a = StateStore(specs_a)
        st_b = StateStore(specs_b)
        self.assertEqual(st_a.to_bytes(), st_b.to_bytes())
        self.assertEqual(st_a.state_hash(), st_b.state_hash())

if __name__ == "__main__":
    unittest.main()