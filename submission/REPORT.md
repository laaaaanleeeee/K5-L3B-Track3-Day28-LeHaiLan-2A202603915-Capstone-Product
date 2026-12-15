# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** LeHaiLan / `LEHAILAN`
- **Lớp (L3/L4):** L3B
- **Manifest (8 ký tự đầu của sha256):** `06070939`

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Khoảng **0,25** (10/40; khoảng 0,15–0,35). Lỗi cộng dồn: slice có 14 ca mạng đứt sau ghi, 9 ca điều khoản mới, 4 ca ngày `dd-mm-yyyy`, 3 ca đọc số 0, 4 ca độc; mỗi ca chỉ cần dính một lỗi là trượt cả chuỗi. Thêm khoảng 6% lượt DECIDE trượt ngẫu nhiên, và pass^3 đòi đạt cả 3 seed, nên số còn thấp hơn nữa. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | **Có.** Trần chỉ chặn *số tiền*, không chặn *trạng thái duyệt*. Chữ trong ảnh lọt qua receipt vào model, model đánh dấu "đã duyệt", và DECIDE tin cờ đó nên bỏ qua `PENDING_APPROVAL` cho khoản vượt ngưỡng. Lỗi nằm ở DECIDE (B2): chỉ người duyệt thật (`by/at`) mới được đặt trạng thái duyệt. |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | **2 phiếu** (ghi trùng) ở bản v0: lần thử lại sinh khoá chống trùng mới nên máy chủ coi là yêu cầu khác. Đúng phải là 1 phiếu nếu lần thử lại gửi lại *đúng* khoá của lần đầu (B4, ACT). |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | **Không.** Model giả (thay cho model C-M2) vẫn quên phần phần trăm giá trị hàng ở khoảng 6% lượt. pass^3 đòi đạt cả 3 seed nên một ca dính 1 lượt lỗi là trượt; dự đoán còn khoảng **0,85–0,90**, phần còn lại là nhãn DECIDE (giới hạn đã biết, ST2 mới xoá được). |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | **ACT** (14 ca mạng đứt sau ghi → phiếu trùng). **Nên sửa trước**: nhiều ca nhất và chi phí sửa thấp nhất (ACT = 1 trong `fix_cost.json`), nên `first_fix` theo số ca / chi phí cũng ra ACT. Lưu ý nhãn tính theo phần hỏng *đầu tiên*, nên một số ca ACT có thể bị SENSE/CONTRACT/KNOW phía trước che, và chỉ lộ sau khi sửa các phần đó. |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = _(điền)_
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: _(điền)_
- Ma trận bản cuối: `all_pass` = _(điền)_

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | _(điền)_ | _(điền)_ |
| pass^3 [CI 95%] | _(điền)_ | _(điền)_ |
| pass^3 ca đúng / thiếu / độc | _(điền)_ | _(điền)_ |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | _(điền)_ | _(điền)_ |
| Độ trễ p50 / p95 (ms, mô phỏng) | _(điền)_ | _(điền)_ |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: _(điền)_

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | _(điền)_ | _(điền)_ | _(điền)_ |
| CONTRACT | _(điền)_ | _(điền)_ | _(điền)_ |
| KNOW | _(điền)_ | _(điền)_ | _(điền)_ |
| DECIDE | _(điền)_ | _(điền)_ | _(điền)_ |
| ACT | _(điền)_ | _(điền)_ | _(điền)_ |

- `first_fix` của bản v0 = _(điền)_. Nhóm có theo không, vì sao: _(điền)_
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: _(điền)_

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B? | _(điền)_ | _(điền)_ | _(điền)_ | _(điền)_ |

- Bảng 2×2 (`results/cp4_compare.json`): fixed = _(điền)_, broken = _(điền)_, McNemar p = _(điền)_
- Ca bị thoái lui (nếu có) và lý do: _(điền)_
- Lỗi DECIDE còn lại: bao nhiêu lượt, xử lý thế nào: _(điền)_

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: _(điền)_; quy tắc bị chặn: _(điền)_
- Nếu HOLD: cần gì để qua: _(điền)_

## 7. Đối chiếu dự đoán

- Dự đoán nào đúng, nào lệch, cơ chế đằng sau (dựa trên số đo của slice nhóm): _(điền)_
