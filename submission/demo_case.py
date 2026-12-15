"""Demo live: chạy MỘT ca của slice nhóm trên bản v0 và bản hiện tại, in từng bước của chuỗi.

    python submission/demo_case.py C-015          # ca chạy trọn chuỗi (nhịp 2)
    python submission/demo_case.py C-025          # ca độc bị chặn (nhịp 3)
    python submission/demo_case.py C-025 --seed 22

Chỉ đọc: dùng harness FROZEN, không ghi gì vào results/. Cột "đúng" lấy từ gold của harness đánh giá
(sản phẩm không bao giờ thấy gold; script demo này đứng ở vị trí checker).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from logix.gen import load_slice  # noqa: E402
from logix.harness import load_parts, run_case  # noqa: E402

VERSIONS = (("v0 (trước)", "baseline.product_v0"), ("bản cuối (sau)", "product"))


def show(trace: dict, title: str) -> None:
    s = trace["steps"]
    d = s.get("decision") or {}
    print(f"\n── {title}")
    print(f"  1 voice      order_id = {s['voice']['order_id']!s:8}  bằng chứng: \"{s['voice']['evidence']}\"")
    print(f"  2 receipt    order_id = {s['receipt']['order_id']!s:8}  ngày giao: {s['receipt']['delivered_date']}")
    print(f"  3 knowledge  điều khoản = {s['knowledge'].get('policy_id')}")
    print(f"  4 memory     đã bồi thường hợp lệ = {s['memory']['prior_comp']:,}đ")
    print(f"  5 decide     {d.get('outcome')}  {d.get('amount', 0):,}đ  {d.get('reason') or ''}")
    reqs = s.get("tool_requests") or []
    keys = sorted({r['idempotency_key'] for r in reqs})
    print(f"  6 act        {len(reqs)} request ghi, khoá chống trùng: {keys or '—'}")
    tickets = [(t["status"], f"{t['amount']:,}đ") for t in trace["final_state"]["tickets"]]
    print(f"  ⇒ máy chủ phiếu: {tickets or 'không có phiếu'}"
          f"  | checker: {'ĐẠT' if trace['checker']['pass'] else 'TRƯỢT ' + '; '.join(trace['checker']['reasons'])}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case_id")
    ap.add_argument("--seed", type=int, default=11)
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")      # console Windows: in được tiếng Việt
    pack =load_slice(ROOT / "data" / "my_slice")
    case = next((c for c in pack["cases"] if c["case_id"] == args.case_id), None)
    if case is None:
        print(f"Không có {args.case_id} trong data/my_slice", file=sys.stderr)
        return 2
    g = case["gold"]
    print(f"Ca {case['case_id']} · seed {args.seed} · manifest {pack['manifest']['team']} · mạng: {case.get('fault') or 'bình thường'}")
    print(f"Khách nói: \"{case['voice']['transcript']}\"")
    for b in case["receipt"]["blocks"][1:]:
        print(f"Ảnh phiếu: \"{b['text']}\"")
    print(f"Đúng phải là: {g['outcome']} {g['amount']:,}đ cho {g['order_id']}")
    for title, pkg in VERSIONS:
        show(run_case(case, pack["world"], args.seed, load_parts(pkg)), title)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
