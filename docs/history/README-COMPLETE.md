# AADD 5.0 Core Complete RC2
Gói tích lũy từ RC1, giữ 10 agent và runtime cũ. 41 playbook chuyên môn dùng chung; không chứa skill nghiệp vụ dự án. Các playbook là hướng dẫn, không phải scanner độc lập.

## Cài đặt
Python 3.10+, Git. `python install.py "D:\\Projects\\App"` để xem trước; thêm `--apply` để cài; thêm `--upgrade` nếu có xung đột đã xem xét. Sao lưu theo đường dẫn installer in ra. Tắt các skill AADD phiên bản cũ. Tên skill vẫn là aadd-v5 để nâng cấp tại chỗ.

## Điều phối
Tại root dự án: `python .aadd/runtime/route.py "sửa phân quyền API" --path backend/auth.py --risk R1`. Router dùng từ khóa Việt/Anh và đường dẫn, không gọi AI/network. Đọc danh sách `load` tương đối với `.aadd/`. Có thể thêm `--add engineering-concurrency`. Không hạ mức rủi ro do router không nhận diện; người điều phối phải kiểm tra diff và tác động thực tế. R0 chỉ dành cho tài liệu/hiển thị không ảnh hưởng logic; R2 cần review độc lập. Không chạy tất cả agent. Dùng `/aadd-v5 doctor` trên Claude hoặc yêu cầu AI đọc skill đã cài.

## Verification
Giữ verify.py RC1: kiểm tra lệnh đã được duyệt, hash policy, fingerprint và exit code. Không dùng gate khai báo cũ làm căn cứ phát hành. CI phải bảo vệ policy, runtime và cấu hình lệnh ở revision tin cậy, do chủ dự án thiết lập. Không chạy lệnh chưa kiểm tra. Chưa có chữ ký evidence, scanner report parser, state machine cưỡng chế hay CI gate sản phẩm hoàn chỉnh. Không tự động deploy. Router không phải security boundary.

## Kiểm thử
`python -m unittest discover -s tests` (17 test trên Linux). Chưa kiểm thử scanner thật, Windows/macOS, phiên AI thật. Chưa nhập mã nguồn Safe-anything/Pentest Agents; playbook được xây dựng theo phương pháp đã trao đổi, không cam kết tương đương từng dòng. Các module là bản hướng dẫn tác nghiệp ngắn, cần mở rộng theo kết quả thực địa.
