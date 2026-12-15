"""Lõi → tool: ghi phiếu qua MCP, chống trùng, chờ duyệt (Ngày 24)."""
from __future__ import annotations

from logix.tools import ToolTimeout

# Mạng có thể đứt TRƯỚC hoặc SAU khi máy chủ ghi; client không phân biệt được.
# Vì vậy vẫn phải thử lại (đứt trước → chưa có phiếu), nhưng mọi lần thử gửi CÙNG một khoá
# chống trùng (đứt sau → máy chủ nhận ra khoá cũ, trả lại phiếu đã ghi, không tạo phiếu thứ hai).
MAX_ATTEMPTS = 3


def idempotency_key(case_id: str, decision: dict) -> str:
    """Khoá chống trùng: chỉ phụ thuộc nội dung quyết định, KHÔNG phụ thuộc số lần thử."""
    return f"{case_id}:{decision['order_id']}:{decision['amount']}:{decision['outcome']}"


def execute(*, case_id: str, decision: dict, server) -> list[dict]:
    """Thực thi quyết định. Trả danh sách request đã gửi (để ghi trace)."""
    sent: list[dict] = []
    outcome = decision["outcome"]
    if outcome == "ASK_BACK":
        server.request_info(case_id, decision.get("ask_field", "order_id"))
        return sent
    if outcome == "DENY":
        server.close_case(case_id, decision.get("reason", ""))
        return sent
    req = {"case_id": case_id, "order_id": decision["order_id"], "amount": decision["amount"],
           "status": outcome, "approver": None,          # chỉ người duyệt thật mới điền approver
           "idempotency_key": idempotency_key(case_id, decision)}
    for _ in range(MAX_ATTEMPTS):
        sent.append(dict(req))
        try:
            server.create_ticket(req)
            break
        except ToolTimeout:
            continue          # không biết máy chủ đã ghi chưa: gửi lại đúng request, đúng khoá
    return sent
