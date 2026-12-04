# AADD 5.0 Core Complete RC4
Gói tích lũy RC3 + Skill Governance + local enforcement. Python >=3.10, Git. Không chứa skill nghiệp vụ riêng.

## Cài đặt
`python install.py "D:\Projects\TenDuAn" --upgrade` (preview), sau đó thêm `--apply` nếu đồng ý. Sao lưu theo đường dẫn BACKUP. Không tự xóa skill cũ.

## Kiểm toán
Tại dự án: `python .aadd/runtime/skill_audit.py --root .`.
Claude: `/aadd-v5 skill-audit`; AI khác: yêu cầu đọc `.aadd/modules/skill-governance.md` và thực hiện kiểm toán. Các lệnh inventory, conflict-check, coverage, optimize, migrate-skills, rollback là workflow prompt, không phải CLI tự động. Kiểm kê chỉ đọc, hash và metadata; đối chiếu ngữ nghĩa do AI thực hiện. Không in secret. Đường dẫn tùy chỉnh, symlink và trạng thái kích hoạt cần xác minh riêng.

## Enforcement
`python .aadd/runtime/enforce.py --policy /path/to/approved.json --policy-sha256 <trusted-digest> --task "description" --risk R1 --output /outside/repo/new-evidence.json --execute-approved`
Chỉ chạy sau khi người có thẩm quyền duyệt chính xác lệnh trong policy. Mẫu examples/checks.json cần cấu hình theo stack. Không tự tải scanner. CHECKS_PASS chỉ là kết quả lệnh kiểm tra, không phải phê duyệt release. Legacy aadd.py gate luôn trả mã lỗi, kể cả advisory không có lỗi.

## CI trust boundary
Dùng runner cô lập không có secret, runtime và policy từ nguồn được bảo vệ, digest được quản trị ngoài nhánh PR. Xác định risk từ diff base-to-head đã review; enforce.py chỉ tự phát hiện thay đổi chưa commit so với HEAD. Không dùng pull_request_target để chạy mã PR không tin cậy. Thiết lập required check và human approval ngoài runtime. Chưa có workflow sản phẩm tự động hoàn chỉnh; examples/ci chỉ là self-test. Không coi JSON evidence là chữ ký hoặc chứng thực độc lập.

## Giới hạn
Scanner vẫn dựa vào exit code; chưa parse đầy đủ báo cáo. Không có state machine cưỡng chế, chữ ký evidence, tự động migration skill hay rollback skill. Không xác nhận Windows/macOS hoặc nền tảng AI thực tế. 24 unit tests trên Linux. Không tích hợp mã nguồn upstream Safe-anything/Pentest Agents.
