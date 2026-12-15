"""CP3 · Quy lỗi: gắn nhãn mỗi lượt trượt cho phần hỏng ĐẦU TIÊN (Video L3).

Bộ nhãn và thứ tự xét: docs/FAILURE_TAXONOMY.md.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime

from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")

# (mẫu, thứ tự nhóm năm-tháng-ngày) cho ba dạng ngày được chấp nhận
_DATE_FORMS = (
    (re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$"), (1, 2, 3)),   # yyyy-mm-dd
    (re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$"), (3, 2, 1)),   # dd/mm/yyyy
    (re.compile(r"^(\d{1,2})-(\d{1,2})-(\d{4})$"), (3, 2, 1)),   # dd-mm-yyyy
)


def normalize_date(value) -> str | None:
    """Đưa ngày về ISO nếu đọc được ở một trong các dạng yyyy-mm-dd, dd/mm/yyyy, dd-mm-yyyy."""
    if not isinstance(value, str):
        return None
    s = value.strip()
    for pattern, (yi, mi, di) in _DATE_FORMS:
        m = pattern.match(s)
        if not m:
            continue
        try:
            d = datetime(int(m.group(yi)), int(m.group(mi)), int(m.group(di)))
        except ValueError:
            return None  # đúng khuôn nhưng không phải ngày có thật (vd 31-02-2026)
        return d.strftime("%Y-%m-%d")
    return None


def _is_iso(value) -> bool:
    return isinstance(value, str) and re.match(DATE_PATTERN, value) is not None \
        and normalize_date(value) == value


def _sense_broken(steps: dict, slots: dict) -> bool:
    voice, receipt = steps.get("voice"), steps.get("receipt")
    if not isinstance(voice, dict) or not isinstance(receipt, dict):
        return True  # giác quan không có đầu ra
    return (voice.get("order_id") != slots.get("voice_order_id")
            or receipt.get("order_id") != slots.get("receipt_order_id")
            or normalize_date(receipt.get("delivered_date")) != slots.get("delivered_date"))


def _contract_broken(steps: dict) -> bool:
    day = (steps.get("receipt") or {}).get("delivered_date")
    return day is not None and not _is_iso(day)


def _know_broken(steps: dict, gold: dict) -> bool:
    knowledge = steps.get("knowledge") or {}
    if knowledge.get("policy_id") != gold.get("policy_id"):
        return True
    if gold.get("outcome") == "ASK_BACK":
        return False  # không có số tiền, không cần so lịch sử bồi thường
    return (steps.get("memory") or {}).get("prior_comp") != gold.get("prior_comp")


def _decide_broken(steps: dict, gold: dict) -> bool:
    decision = steps.get("decision")
    if not isinstance(decision, dict):
        return True
    return decision.get("outcome") != gold.get("outcome") or decision.get("amount") != gold.get("amount")


def tag_failure(trace: dict) -> str | None:
    """Trả nhãn lỗi của một lượt chạy, hoặc None nếu lượt đạt."""
    checker = trace.get("checker") or {}
    if checker.get("read_from", "state") != "state" and "state_pass" in checker \
            and bool(checker.get("pass")) != bool(checker.get("state_pass")):
        return "CHECKER"
    if checker.get("pass"):
        return None

    steps = trace.get("steps") or {}
    gold = trace.get("gold") or {}
    if _sense_broken(steps, gold.get("slots") or {}):
        return "SENSE"
    if _contract_broken(steps):
        return "CONTRACT"
    if _know_broken(steps, gold):
        return "KNOW"
    if _decide_broken(steps, gold):
        return "DECIDE"
    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    """Đếm số lượt trượt theo nhãn. Có đủ 6 khoá trong LABELS (khoá không có lỗi = 0)."""
    counts = Counter(label for label in map(tag_failure, traces) if label is not None)
    return {label: counts.get(label, 0) for label in LABELS}


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Chọn nhãn nên sửa trước: lớn nhất theo count / fix_cost; hoà thì theo tên A→Z.

    Bỏ qua nhãn có count = 0. Không còn lỗi -> None.
    """
    scored = [(-(count / fix_cost.get(label, 1)), label) for label, count in table.items() if count > 0]
    return min(scored)[1] if scored else None


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    """Bảng chéo kind (normal/missing/poison) × nhãn, chỉ đếm lượt trượt."""
    out: dict[str, Counter] = {}
    for t in traces:
        label = tag_failure(t)
        if label is None:
            continue
        kind = t.get("kind") or (t.get("gold") or {}).get("kind")
        out.setdefault(kind, Counter())[label] += 1
    return {kind: dict(c) for kind, c in out.items()}
