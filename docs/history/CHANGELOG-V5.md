# 5.0 RC1
- Đóng SQLite connection sau transaction; fingerprint thêm Git index và độ dài file.
- CLI verification kiểm digest policy, từ chối output tồn tại trước khi chạy, từ chối launcher batch Windows.
- Installer preflight, backup khi nâng cấp, phục hồi khi lỗi thông thường; rollback sau cài đặt thủ công.
- 5 test mới, tổng 11; CI matrix mẫu chưa chạy.
- Giữ nguyên 10 agent và playbook tổng quát. Không bổ sung nghiệp vụ riêng.
