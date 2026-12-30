from __future__ import annotations

import hashlib
import re
import struct
from typing import Any, Iterable, Mapping

NODE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")

I32_MIN = -(1 << 31)
I32_MAX = (1 << 31) - 1
U8_MIN = 0
U8_MAX = (1 << 8) - 1

# 4.3 冻结的 9 种 node.kind；未知 kind 必须白名单报错
KNOWN_KINDS = frozenset({
    "event_source",
    "sensor_channel",
    "neuron",
    "gate",
    "select",
    "hysteresis",
    "confidence_export",
    "effect",
    "constant",
})

# 4.5 槽位声明顺序（也是 state_hash 拼接顺序）
SLOT_LAYOUT = {
    "event_source": (),
    "sensor_channel": (("refractory", "i32"),),
    "neuron": (("v", "i32"), ("refractory", "i32")),
    "gate": (),
    "select": (),
    "hysteresis": (("state", "u8"), ("cnt", "i32")),
    "confidence_export": (),
    "effect": (),
    "constant": (),
}

STRUCT_FORMATS = {
    "i32": "<i",
    "u8": "<B",
}


class StateError(Exception):
    def __init__(
        self,
        rule_id: str,
        node_id: str,
        expected: Any,
        actual: Any,
        hint: str = "",
    ) -> None:
        self.rule_id = rule_id
        self.node_id = node_id
        self.expected = expected
        self.actual = actual
        self.hint = hint
        super().__init__(
            f"{rule_id} node={node_id} expected={expected!r} actual={actual!r} {hint}".strip()
        )


class StateStore:
    def __init__(self, node_specs: Iterable[tuple[str, str, int]]) -> None:
        # 传入 (node_id, kind, index)，按 index 升序参与 state_hash
        self._kinds: dict[str, str] = {}
        self._indices: dict[str, int] = {}
        self._id_by_index: dict[int, str] = {}
        self._slots: dict[str, dict[str, int]] = {}

        seen_indices: set[int] = set()
        for node_id, kind, index in node_specs:
            if not isinstance(node_id, str) or not NODE_ID_RE.fullmatch(node_id):
                raise StateError(
                    "STATE_NODE_ID",
                    str(node_id),
                    "match ^[a-z][a-z0-9_]{0,31}$",
                    node_id,
                )
            if kind not in KNOWN_KINDS:
                raise StateError(
                    "STATE_UNKNOWN_KIND",
                    node_id,
                    sorted(KNOWN_KINDS),
                    kind,
                )
            if type(index) is not int or index < 0 or index > I32_MAX:
                raise StateError(
                    "STATE_INDEX_RANGE",
                    node_id,
                    "0..2^31-1",
                    index,
                )
            if node_id in self._kinds:
                raise StateError("STATE_DUPLICATE_NODE", node_id, "unique node_id", node_id)
            if index in seen_indices:
                raise StateError("STATE_DUPLICATE_INDEX", node_id, "unique index", index)

            self._kinds[node_id] = kind
            self._indices[node_id] = index
            self._id_by_index[index] = node_id
            self._slots[node_id] = {name: 0 for name, _ in SLOT_LAYOUT[kind]}
            seen_indices.add(index)

    def _require_node(self, node_id: str) -> None:
        if node_id not in self._kinds:
            raise StateError("STATE_UNKNOWN_NODE", str(node_id), "declared node_id", node_id)

    def _validate_slot_value(
        self,
        node_id: str,
        slot: str,
        kind: str,
        value: Any,
    ) -> int:
        # 严格拒绝 bool、float、字符串等；不做 int(1.5) 截断
        if type(value) is not int:
            raise StateError("STATE_TYPE_ERROR", node_id, "int", type(value).__name__)

        layout = dict(SLOT_LAYOUT[kind])
        typ = layout[slot]

        if typ == "i32":
            if value < I32_MIN or value > I32_MAX:
                raise StateError(
                    "STATE_RANGE_ERROR",
                    node_id,
                    f"i32 {I32_MIN}..{I32_MAX}",
                    value,
                )
        elif typ == "u8":
            if value < U8_MIN or value > U8_MAX:
                raise StateError(
                    "STATE_RANGE_ERROR",
                    node_id,
                    f"u8 {U8_MIN}..{U8_MAX}",
                    value,
                )

        if slot == "refractory" and value < 0:
            raise StateError("STATE_RANGE_ERROR", node_id, "refractory >= 0", value)

        return value

    def read(self, node_id: str) -> dict[str, int]:
        self._require_node(node_id)
        # 返回拷贝，防止外部通过活引用绕过 write 校验
        return dict(self._slots[node_id])

    def write(
        self,
        node_id: str,
        updates: Mapping[str, int] | None = None,
        **kwargs: int,
    ) -> None:
        self._require_node(node_id)

        if updates is not None and kwargs:
            raise StateError(
                "STATE_WRITE_ARGS",
                node_id,
                "either mapping or kwargs",
                "both",
            )

        if updates is None:
            data: Mapping[str, int] = kwargs
        else:
            if not isinstance(updates, Mapping):
                raise StateError(
                    "STATE_WRITE_ARGS",
                    node_id,
                    "Mapping",
                    type(updates).__name__,
                )
            data = updates

        kind = self._kinds[node_id]
        valid_slots = {name for name, _ in SLOT_LAYOUT[kind]}

        for slot in data:
            if slot not in valid_slots:
                raise StateError(
                    "STATE_UNKNOWN_SLOT",
                    node_id,
                    sorted(valid_slots),
                    slot,
                )

        # 阶段 1：全量校验，暂不写入任何内部状态
        validated: dict[str, int] = {}
        for slot, value in data.items():
            validated[slot] = self._validate_slot_value(node_id, slot, kind, value)

        # 阶段 2：全部合法后再统一写入，保证原子性
        for slot, value in validated.items():
            self._slots[node_id][slot] = value

    def to_bytes(self) -> bytes:
        chunks: list[bytes] = []
        for index in sorted(self._id_by_index):
            node_id = self._id_by_index[index]
            kind = self._kinds[node_id]
            for slot, typ in SLOT_LAYOUT[kind]:
                chunks.append(struct.pack(STRUCT_FORMATS[typ], self._slots[node_id][slot]))
        return b"".join(chunks)

    def state_hash_bytes(self) -> bytes:
        # M0 当前口径：裸 sha256(snapshot)
        # 是否加 DFLANG/state/v1\n 域前缀/绑定 ir_canonical_hash 仍为 PENDING-DECISION
        return hashlib.sha256(self.to_bytes()).digest()

    def state_hash(self) -> str:
        return self.state_hash_bytes().hex()