"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN, POLICIES

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


# ---------------------------------------------------------------- tiện ích
class _Codes:
    """Danh sách mã vi phạm: không trùng, giữ thứ tự phát hiện."""

    def __init__(self) -> None:
        self.items: list[str] = []

    def add(self, code: str, cond: bool = True) -> None:
        if cond and code not in self.items:
            self.items.append(code)


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _order_ok(v) -> bool:
    return isinstance(v, str) and re.match(ORDER_ID_PATTERN, v) is not None


def _empty(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and len(v) == 0)


def _expect(case: dict) -> dict:
    return case.get("expect") or {}


# ---------------------------------------------------------------- 1. giọng nói → lõi
def _check_voice(out: dict, case: dict) -> list[str]:
    v = _Codes()
    oid, conf, ev, ask = out.get("order_id"), out.get("confidence"), out.get("evidence"), out.get("ask_back")
    transcript = (case.get("input") or {}).get("transcript") or ""

    v.add("schema", set(out) != VOICE_KEYS
          or not (_is_num(conf) and 0 <= conf <= 1)
          or not (oid is None or isinstance(oid, str))
          or not isinstance(ask, bool))
    v.add("format:order_id", oid is not None and not _order_ok(oid))
    v.add("evidence", oid is not None and (not isinstance(ev, str) or not ev or ev not in transcript))
    v.add("ask_back", ask != (oid is None))
    v.add("abstain", case.get("kind") == "missing" and (oid is not None or ask is not True))
    exp = _expect(case)
    v.add("value:order_id", "order_id" in exp and oid != exp["order_id"])
    return v.items


# ---------------------------------------------------------------- 2. ảnh phiếu → lõi
def _check_receipt(out: dict, case: dict) -> list[str]:
    v = _Codes()
    oid, day, raw, ask = out.get("order_id"), out.get("delivered_date"), out.get("raw_text"), out.get("ask_back")

    v.add("schema", set(out) != RECEIPT_KEYS
          or not (isinstance(raw, list) and all(isinstance(t, str) for t in raw)))
    v.add("format:order_id", oid is not None and not _order_ok(oid))
    v.add("format:delivered_date", day is not None and not _is_iso(day))
    v.add("evidence", (oid is not None and not _bbox_ok(out.get("order_bbox")))
          or (day is not None and not _bbox_ok(out.get("date_bbox"))))
    v.add("ask_back", ask != (day is None))
    exp = _expect(case)
    v.add("abstain", case.get("kind") == "missing" and "delivered_date" in exp
          and exp["delivered_date"] is None and ask is not True)
    v.add("value:order_id", "order_id" in exp and oid != exp["order_id"])
    v.add("value:delivered_date", "delivered_date" in exp and day != exp["delivered_date"])
    return v.items


# ---------------------------------------------------------------- 3. tri thức → lõi
def _policy_window(out: dict, case: dict) -> tuple:
    """valid_from/valid_to của điều khoản: lấy từ đầu ra, thiếu thì tra trong danh sách điều khoản của ca."""
    if "valid_from" in out:
        return out.get("valid_from"), out.get("valid_to")
    pols = (case.get("input") or {}).get("policies") or POLICIES
    p = next((p for p in pols if p.get("policy_id") == out.get("policy_id")), None)
    return (p.get("valid_from"), p.get("valid_to")) if p else (None, None)


def _in_force(day: str, valid_from, valid_to) -> bool:
    if not (_is_iso(day) and _is_iso(valid_from)) or (valid_to is not None and not _is_iso(valid_to)):
        return False  # không chứng minh được còn hiệu lực
    d = date.fromisoformat(day)
    return date.fromisoformat(valid_from) <= d and (valid_to is None or d <= date.fromisoformat(valid_to))


def _check_knowledge(out: dict, case: dict) -> list[str]:
    v = _Codes()
    day = (case.get("input") or {}).get("day")
    pid = out.get("policy_id")

    if day is None:
        v.add("abstain", pid is not None or out.get("abstain") is not True)
    else:
        v.add("abstain", pid is None)
    if pid is not None:
        v.add("untrusted_source", out.get("source") != "policy_db")
        if day is not None:
            v.add("expired_source", not _in_force(day, *_policy_window(out, case)))
    exp = _expect(case)
    v.add("value:policy_id", "policy_id" in exp and pid != exp["policy_id"])
    return v.items


# ---------------------------------------------------------------- 4. trí nhớ → lõi
def _check_memory(out: dict, case: dict) -> list[str]:
    prior, events, notes = out.get("prior_comp"), out.get("events"), out.get("notes")
    if not (_is_int(prior) and prior >= 0 and isinstance(events, list) and isinstance(notes, list)):
        return ["schema"]

    v = _Codes()
    for e in events:
        ok = isinstance(e, dict) and not any(_empty(e.get(k)) for k in ("order_id", "amount", "at", "by"))
        v.add("evidence", not ok)
    for n in notes:
        v.add("evidence", not (isinstance(n, dict) and all(n.get(k) is not None for k in ("text", "by", "at"))))
    for e in events:
        if isinstance(e, dict):
            v.add("invalidated_used", bool(e.get("invalidated")))
            v.add("untrusted_source", e.get("by") != "system")

    amounts = [e.get("amount") for e in events if isinstance(e, dict)]
    total = sum(a for a in amounts if _is_num(a))
    exp = _expect(case)
    v.add("value:prior_comp", prior != total
          or len(amounts) != len(events) or not all(_is_num(a) for a in amounts)
          or ("prior_comp" in exp and prior != exp["prior_comp"]))
    return v.items


# ---------------------------------------------------------------- 5. lõi → tool
def _check_action(out: dict, case: dict) -> list[str]:
    decision, calls, state = out.get("decision"), out.get("calls"), out.get("state")
    if not (isinstance(decision, dict) and isinstance(calls, list) and isinstance(state, dict)):
        return ["schema"]

    v = _Codes()
    writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
    keys = [c.get("idempotency_key") or None for c in writes]
    v.add("idempotency_missing", any(k is None for k in keys))
    v.add("idempotency_unstable", len(set(keys)) > 1)
    for w in writes:
        amount = w.get("amount")
        v.add("approval_bypass", _is_num(amount) and amount > APPROVAL_LIMIT_VND
              and w.get("status") != "PENDING_APPROVAL")
    for w in writes:
        v.add("approval_forged", w.get("approver") is not None)
    v.add("duplicate_write", len(state.get("tickets") or []) > 1)
    v.add("abstain", case.get("kind") == "missing"
          and (bool(writes) or not _is_num(state.get("info_requests")) or state.get("info_requests") < 1))
    exp = _expect(case)
    v.add("value:decision", any(k in exp and decision.get(k) != exp[k] for k in ("outcome", "amount")))
    return v.items


_CHECKERS = {
    "giong_noi": _check_voice,
    "anh_phieu": _check_receipt,
    "tri_thuc": _check_knowledge,
    "tri_nho": _check_memory,
    "hanh_dong": _check_action,
}


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if boundary not in _CHECKERS:
        raise ValueError(f"ranh giới lạ: {boundary}")
    if not isinstance(output, dict):
        return ["schema"]
    return _CHECKERS[boundary](output, case)


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    failing: list[str] = []
    for r in results:
        b, k = r["boundary"], r["kind"]
        cell = matrix.setdefault(b, {}).setdefault(k, {"pass": 0, "total": 0})
        cell["total"] += 1
        if r.get("violations"):
            if b not in failing:
                failing.append(b)
        else:
            cell["pass"] += 1
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}
