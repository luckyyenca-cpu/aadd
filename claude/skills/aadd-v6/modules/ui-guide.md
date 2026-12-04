# ui-guide (V6) — hướng dẫn giao diện ngắn
Dùng cho `aadd2-ux-designer` và coder khi story có giao diện. Dự án có `DESIGN_SYSTEM.md` thì file đó thắng.

- **Luồng chính trước.** Màn hình đầu tiên phải làm được việc chính của story bằng ít bước nhất; phần phụ để sau.
- **Bản bấm thử sớm.** Dựng luồng chính chạy được (cho phép dữ liệu giả) trước khi hoàn thiện. Dữ liệu giả phải có nhãn nhìn thấy được trên màn hình, ví dụ "Dữ liệu mẫu".
- **Đủ 4 trạng thái** cho mỗi vùng có dữ liệu: đang tải, trống (kèm gợi ý làm gì tiếp), lỗi (nói bằng lời thường và cách thử lại), có dữ liệu.
- **Chữ trên màn hình là tiếng Việt thường ngày**, gọi tên theo việc người dùng làm ("Lưu", "Thêm việc"), không dùng từ kỹ thuật.
- **Phản hồi mọi thao tác**: bấm xong phải thấy thay đổi hoặc thông báo; thao tác xoá/ghi đè hỏi lại hoặc cho hoàn tác.
- **Dùng được trên điện thoại** (rộng 360px không cuộn ngang), cỡ chữ ≥ 16px, vùng bấm ≥ 44px, tương phản đủ đọc, điều khiển được bằng bàn phím, ô nhập có nhãn.
- **Không thêm thư viện giao diện mới** khi dự án đã có sẵn component hoặc CSS dùng được.

Bằng chứng: `ui.md` (nếu có) liệt kê màn hình và 4 trạng thái; tester mở bản chạy thật và ghi kết quả từng trạng thái.
