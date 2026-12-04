# Thẩm định tĩnh AADD gốc
- ZIP 15 file, 10 agent (README ghi 9 nhưng liệt kê 10); đường dẫn ZIP dùng backslash, có thể gây lỗi giải nén đa nền tảng.
- SKILL tham chiếu runner không được cung cấp nhưng ZIP không chứa runner; không thể xác minh ngân sách, auth check, commit filter hoặc headless permissions được mô tả.
- Installer ghi đè statusLine, env compact và skill; backup agent/settings có tên cố định, có thể mất backup cũ; bash copy trước khi kiểm Node/JSON nên có thể cài dở. Không ép compact 30% ở v2.
- Reviewer đã có OWASP/dependency audit; thiếu gate chuyên sâu, evidence freshness, threat model và quy trình xử lý finding. Quyền giới hạn bằng prompt không cưỡng chế file system.
- Plan tạo Todo trước gate, next không kiểm approval lưu bền; resume dựa vào file hợp lệ chưa định nghĩa freshness. V2 bổ sung quy tắc approval và stale evidence.
- Lối nhanh vẫn cần tester/reviewer; chạy song song có thể review trước khi test thay đổi. V2 yêu cầu gate cuối trên diff hiện tại.
- Chưa có Codex adapter, handoff contract, phân loại dữ liệu, asset QA, hay kiến trúc 4 thư mục tùy chọn.
- So sánh Safe-anything/Pentest Agents chỉ ở mức mô tả: AADD quản trị SDLC, Safe-anything quét code/secret/config/dependency/AI setup, Pentest Agents chuyên môn hóa review theo bề mặt tấn công. Không xác minh upstream hoặc số agent thực tế.
