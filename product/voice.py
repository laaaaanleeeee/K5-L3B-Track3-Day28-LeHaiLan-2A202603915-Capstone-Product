"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
# Từ đệm bỏ qua khi đọc dãy số. "không" KHÔNG nằm ở đây: giữa dãy số nó là số 0 ("hai không bảy" = 207).
FILLERS = {"à", "ừ", "ờ", "ơ", "thì", "là", "số"}
ID_DIGITS = 3
SPOKEN_PREFIX = "đê hát"
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_TOKEN = re.compile(r"[^\s,.!?…]+")


def _written_candidates(transcript: str) -> list[tuple[int, str, str, float]]:
    return [(m.start(), f"DH-{m.group(2)}", m.group(0), 0.95) for m in _WRITTEN.finditer(transcript)]


def _spoken_candidates(transcript: str) -> list[tuple[int, str, str, float]]:
    """Mỗi lần khách đọc "đê hát" + đúng 3 chữ số là một ứng viên. Đọc dở (< 3 số) thì bỏ, không tự điền."""
    low = transcript.lower()          # chữ tiếng Việt giữ nguyên độ dài khi lower, vị trí vẫn khớp transcript
    out = []
    start = low.find(SPOKEN_PREFIX)
    while start >= 0:
        digits: list[str] = []
        end = start + len(SPOKEN_PREFIX)
        for tok in _TOKEN.finditer(low, start + len(SPOKEN_PREFIX)):
            word = tok.group(0)
            if word in WORD2DIGIT:
                digits.append(WORD2DIGIT[word])
                end = tok.end()
                if len(digits) == ID_DIGITS:
                    break
            elif word in FILLERS:
                continue
            else:
                break
        if len(digits) == ID_DIGITS:
            out.append((start, "DH-" + "".join(digits), transcript[start:end], 0.8))
        start = low.find(SPOKEN_PREFIX, start + 1)
    return out


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md)."""
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    candidates = _written_candidates(transcript) + _spoken_candidates(transcript)
    if not candidates:
        return out                    # không có mã đủ 3 chữ số: hỏi lại khách
    # Khách nhầm rồi tự sửa trong cùng cuộc gọi: mã nói SAU CÙNG là mã khách muốn nói.
    _, order_id, evidence, confidence = max(candidates, key=lambda c: c[0])
    out.update(order_id=order_id, confidence=confidence, evidence=evidence, ask_back=False)
    return out
