# AADD 5.0 Core Complete RC3
Bản tích lũy RC2: 41 module được bổ sung checklist riêng, giữ 10 agent. Không chứa skill game hoặc phối hợp AI đặc thù.

## Cài đặt
Python 3.10+, Git. `python install.py PROJECT --upgrade` xem trước; `python install.py PROJECT --upgrade --apply` cài đặt và sao lưu file thay thế. Không cần cài RC2 trước. Ngừng kích hoạt các skill AADD cũ. Các module được cài vào `.aadd/modules`, runtime vào `.aadd/runtime`. Adapter Claude và Codex dùng độc lập.

## Sử dụng tại project root
- `python .aadd/runtime/route.py "task" --path relative/file --risk R1` chọn module; đọc đường dẫn trả về tương đối với `.aadd/`.
- `python .aadd/runtime/scanner_plan.py --root .` đề xuất scanner theo manifest ở root/frontend/backend, không thực thi hoặc cài đặt. Kiểm tra phiên bản CLI, phạm vi và quyền truy cập mạng trước khi duyệt. Nhiều manifest cần kiểm tra tất cả, không chọn chỉ một.
- `verify.py` chạy policy được duyệt theo hướng dẫn runtime hiện có. Không coi exit code đơn lẻ là bằng chứng đầy đủ; kiểm tra báo cáo scanner riêng. Không sử dụng gate khai báo cũ để cấp phép release.

## Giới hạn
Router theo quy tắc, không phải bộ phân loại ngữ nghĩa hoàn chỉnh. Scanner plan không bao phủ mọi stack, không tích hợp mã nguồn Safe-anything/Pentest Agents, không tự cài công cụ. RC4 vẫn cần trusted CI, xác thực evidence và phân tích báo cáo. Kiểm thử Linux 21/21; chưa chạy scanner thực, Windows/macOS hoặc các AI host. Không phải stable.
