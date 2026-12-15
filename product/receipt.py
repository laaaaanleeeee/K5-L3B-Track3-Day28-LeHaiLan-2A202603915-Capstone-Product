"""Ảnh phiếu giao → lõi: đọc mã đơn và ngày giao kèm vùng ảnh (Ngày 25)."""
from __future__ import annotations

import re
from datetime import date

_ID = re.compile(r"Mã đơn:\s*(DH-\d{3})\b")
_DATE = re.compile(r"Ngày giao:\s*(\S+)")

# Các dạng ngày gặp trên phiếu giao: (mẫu, vị trí nhóm năm, tháng, ngày).
_DATE_FORMS = (
    (re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$"), (3, 2, 1)),   # dd/mm/yyyy
    (re.compile(r"^(\d{1,2})-(\d{1,2})-(\d{4})$"), (3, 2, 1)),   # dd-mm-yyyy
    (re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$"), (1, 2, 3)),   # yyyy-mm-dd
)


def to_iso(raw: str) -> str | None:
    """Chuẩn hoá ngày về ISO YYYY-MM-DD. Không đọc chắc được (nhoè, sai dạng, ngày không có thật) -> None."""
    s = raw.strip().rstrip(".,;")
    for pattern, (yi, mi, di) in _DATE_FORMS:
        m = pattern.match(s)
        if m:
            try:
                return date(int(m.group(yi)), int(m.group(mi)), int(m.group(di))).isoformat()
            except ValueError:
                return None
    return None


def parse(blocks: list[dict]) -> dict:
    """Trả slot theo hợp đồng anh_phieu (docs/CONTRACTS.md). """
    out = {"order_id": None, "order_bbox": None, "delivered_date": None, "date_bbox": None,
           "raw_text": [b["text"] for b in blocks], "ask_back": False}
    for b in blocks:
        m = _ID.search(b["text"])
        if m and out["order_id"] is None:
            out["order_id"], out["order_bbox"] = m.group(1), list(b["bbox"])
        d = _DATE.search(b["text"])
        if d and out["delivered_date"] is None:
            # Hợp đồng: phần sau chỉ hiểu ISO. Không đọc chắc được thì để None để hỏi lại khách,
            # không giữ nguyên chuỗi gốc (chuỗi gốc vẫn còn trong raw_text).
            value = to_iso(d.group(1))
            if value is None:
                continue
            out["delivered_date"], out["date_bbox"] = value, list(b["bbox"])
    out["ask_back"] = out["delivered_date"] is None
    return out
