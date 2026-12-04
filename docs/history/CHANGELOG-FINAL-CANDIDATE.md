# AADD 5.0 Core Complete · Final Candidate

So với ZIP RC5, giữ nguyên nội dung 43 module, 10 định nghĩa agent và các workflow cũ. Bổ sung hướng dẫn runtime bị thiếu trong cả hai adapter.

- **Quản lý gói** — staging ngoại tuyến theo nội dung, pin tên/phiên bản/digest, lưu người duyệt, cài và cập nhật bằng giao dịch SQLite, kiểm toàn vẹn khi đọc và rollback.
- **Router và kiểm kê** — chuẩn hóa đường dẫn đa nền tảng, bổ sung module theo manifest công nghệ và phụ thuộc bắc cầu. Audit báo skill trùng tên khác nội dung và độ phủ file theo catalog.
- **Kiểm thử và CI** — kiểm JSON do chính tiến trình scanner xuất, ghi digest báo cáo. Runner đối chiếu checkout sạch, baseline tổ tiên, commit, hash policy và binary. Bằng chứng gắn với task và run.
- **Trạng thái** — lưu lịch sử theo giao dịch, kiểm các bước bắt buộc, pin evidence và reviewer độc lập ở R2.
- **Installer** — nhận diện file RC5 bằng manifest SHA-256, phát hiện xung đột, ghi backup/journal, thay từng file nguyên tử, khóa phiên cài và khôi phục có kiểm tra nội dung.
- **Benchmark** — sáu ca ghép cặp, tokenizer BPE cục bộ tái lập được, hỗ trợ tokenizer.json được duyệt. Xem TEST-REPORT.md và benchmarks/windows-result.json.

