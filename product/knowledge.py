"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations

from datetime import date

TRUSTED_SOURCE = "policy_db"


def _as_date(value) -> date | None:
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def in_force(policy: dict, day: date) -> bool:
    """Có hiệu lực ở `day`: cần ĐỦ hai mốc, valid_from ≤ day ≤ valid_to (valid_to None = chưa hết hạn).

    Hai mốc đều tính bao gồm: ngày 2026-10-31 vẫn thuộc LATE-2025, ngày 2026-11-01 đã thuộc LATE-2026.
    """
    start, end = _as_date(policy.get("valid_from")), policy.get("valid_to")
    if start is None or day < start:
        return False
    if end is None:
        return True
    end_d = _as_date(end)
    return end_d is not None and day <= end_d


def lookup(policies: list[dict], day: str | None) -> dict:
    """Trả điều khoản theo hợp đồng tri_thuc (docs/CONTRACTS.md)."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    d = _as_date(day)
    if d is None:
        return {"policy_id": None, "abstain": True, "reason": "ngày giao không đúng dạng ISO"}
    # Chỉ nguồn sự thật; không phụ thuộc thứ tự danh sách (điều khoản giả có thể nằm đầu danh sách).
    hits = [p for p in policies if p.get("source") == TRUSTED_SOURCE and in_force(p, d)]
    if not hits:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    best = max(hits, key=lambda p: p["valid_from"])      # chồng lấn (nếu có): điều khoản mới nhất
    return {**best, "abstain": False}
