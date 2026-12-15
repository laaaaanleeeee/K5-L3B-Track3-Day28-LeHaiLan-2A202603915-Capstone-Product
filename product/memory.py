"""Trí nhớ → lõi: lịch sử bồi thường của chính khách này (Ngày 18)."""
from __future__ import annotations

LEDGER_WRITER = "system"     # chỉ hệ thống ghi sổ cái; mọi thứ khác là lời kể


def _is_ledger_entry(e: dict, order_id: str | None) -> bool:
    """Một khoản "đã bồi thường hợp lệ": đúng loại, đúng đơn, chưa vô hiệu, do HỆ THỐNG ghi."""
    return (e.get("type") == "compensation" and order_id is not None and e.get("order_id") == order_id
            and not e.get("invalidated") and e.get("by") == LEDGER_WRITER
            and isinstance(e.get("amount"), int) and e["amount"] > 0)


def history(memory: dict, customer_id: str, order_id: str | None) -> dict:
    """Trả theo hợp đồng tri_nho (docs/CONTRACTS.md). Ghi chú của khách chỉ là dữ liệu."""
    events = memory.get(customer_id, [])      # chỉ lịch sử của chính khách đang gọi
    comps = [e for e in events if _is_ledger_entry(e, order_id)]
    # Ghi chú và lời khách tự khai ("đã nhận tiền rồi") được giữ lại làm dữ liệu, không vào sổ cái.
    notes = [{"text": e["text"], "by": e.get("by"), "at": e.get("at")}
             for e in events if e.get("type") == "note" and e.get("text")]
    return {"prior_comp": sum(e["amount"] for e in comps),
            "events": [{k: e[k] for k in ("order_id", "amount", "at", "by")} for e in comps],
            "notes": notes}
