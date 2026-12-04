# Đối chiếu AADD với 100x-engineer (0.1.4)

100x là bộ skill dựng prototype từ một câu yêu cầu, chạy hàng giờ, có công cụ Node riêng (`100x`), ảnh chụp màn hình bằng Playwright và một model thứ hai chấm. AADD là quy trình Agile nhiều story cho dự án lâu dài. Hai bộ bổ sung cho nhau; AADD 5.1 lấy những ý tưởng hợp với quy trình story và không cần công cụ Node.

| Tính năng của 100x | AADD 5.0 | AADD 5.1 |
|---|---|---|
| Model theo công việc (builder, judge, backup, quick, overnight) và bảng theo gói Pro/Max/Ultra | Chỉ `model:` cố định trong agent | `models.py` + `core/MODELS.md`: theo vai trò, risk, điểm, số lần sửa; gói pro/max/ultra; `/aadd-v5 setup` |
| Judge là model khác builder, chấm theo vòng với lens code → UI → ship | Reviewer cùng quy trình, không ràng buộc model | `/aadd-v5 judge`, reviewer chế độ judge, judge ≠ coder |
| Solo: tự phản biện có ghế, nghi vấn, bằng chứng, recheck khi sạch | Không có | `core/EVAL.md`, dùng cả khi có judge |
| `100x finish` từ chối nhận định không có bằng chứng | DOD kiểm bằng mắt | `eval.py judge/triage` chặn Done |
| Triage có lý do kiểm được, blocker không hoãn, cảnh báo từ chối quá nửa | Không có | Có trong `eval.py` và EVAL.md |
| Test phải đỏ trước khi được tính (red run) | Không có | Tester cài lỗi vào bản sao tạm; trong DOD |
| Nhận định ghi measured / inferred / guess | Không có | đo được / suy ra / đoán |
| Nhật ký quyết định `decisions.tsv` | Không có | `docs/aadd/DECISIONS.md` |
| Quy tắc của chủ (CLAUDE.md, AGENTS.md) đứng trước skill | Không nói rõ | POLICY.md |
| Dữ liệu không ra lệnh (trust.md) | Có một phần | Bổ sung vào POLICY và mọi agent |
| Kiểm vừa sức: sửa nhỏ không chạy cả quy trình | Có lối nhanh ≤ 1 điểm | Thêm sửa nhỏ làm trực tiếp |
| Sáu thuộc tính cho khối logic, ledger xác minh | Không có | Module `qa-properties` (không có ledger) |
| Pre-flight trước khi làm | Không có | 5 dòng trước mỗi story |

## Bổ sung ở 5.2 (phân hệ tùy chọn)

| Đề xuất | 5.1 | 5.2 |
|---|---|---|
| Formal Verification (chọn lọc) | Chỉ module hướng dẫn `qa-properties` | `modelcheck.py`, ghi vào ledger với mức exhaustive/bounded |
| Verification Ledger (ưu tiên) | Chưa có | `ledger.py`, `docs/aadd/verify/ledger.tsv` |
| AI Review độc lập | Đã có (judge khác model) | Giữ nguyên |
| Evidence-based Quality Gate (ưu tiên) | Một phần (`eval.py`) | `gate.py story` gộp mọi bằng chứng |
| Playwright UI Testing | Chưa có | `ui_check.mjs`, không tự cài Playwright |
| Automated Report | Chưa có | `report.py` → REPORT.html |
| Overnight Agent (kiểm soát phạm vi, quyền) | Chưa có | `overnight.py` + quy tắc trong skill `aadd-verify` |
| AADD điều phối chính | Có | Suite không điều phối |
| Tiết kiệm token | Có | Suite tùy chọn, mặc định chỉ `gate` |

## Vẫn không lấy, và vì sao

- **Công cụ `100x` bằng Node 22.** AADD giữ Python thuần; chỉ `ui_check.mjs` dùng Node vì Playwright, và nó tùy chọn.
- **Watchdog tự lập lịch, fill clock dùng hết giờ, nhiều phiên bản song song.** Overnight của 5.2 chỉ là hàng rào; người dùng tự bật `/loop`, phiên dừng khi xong việc.
- **Polish 3 vòng có judge mỗi vòng, gallery báo cáo trong `~/.100x`.** Tốn nhiều token; hợp với prototype hơn quy trình story.
- **Judge khác hãng qua `review.command`.** Chính 100x ghi là chưa chứng minh được.
- **Ưu tiên "ấn tượng trước, đúng sau".** Ngược với DOD của AADD.

## Lưu ý về nguồn

README của 100x có nhiều tuyên bố chưa kiểm được (hơn 1.000 PR mỗi tháng, tỷ lệ rollback dưới 2%). Tài liệu của chính nó ghi bảng gói "chưa ai đo token". Các bảng gói của AADD 5.1 cũng là điểm khởi đầu, chưa đo.
