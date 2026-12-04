# Audit Final Candidate

Nguồn đầu vào là AADD-5.0-Core-Complete-RC5.zip có SHA-256 `3102a401e56d60c4f75ac0883be744def7cd0537ccded17293bffb5a5cdb17a2`. Đối chiếu trực tiếp ZIP với cây phân phối cho thấy đủ mọi file đầu vào. Từng file trong 43 module và 10 định nghĩa agent giữ nguyên từng byte. Catalog dùng lại từ RC5. Không thêm module nghiệp vụ hoặc bộ điều phối AI thứ hai.

| Quan sát trong RC5 | Thay đổi và phạm vi bảo đảm |
|---|---|
| Registry có inspect/compare, chưa có trạng thái cài | packages.py sao chép từng file vào staging rồi kiểm lại manifest. Một tên + phiên bản chỉ gắn với một digest. Con trỏ hoạt động và lịch sử chuyển bằng giao dịch SQLite. current xác minh lại nội dung. Bản từng stage có thể còn trên đĩa sau giao dịch lỗi. |
| Router theo từ khóa và mandatory; audit chỉ nhóm trùng hash | Router bổ sung phụ thuộc và nhận dạng manifest công nghệ. Audit báo cùng tên khác nội dung, phân biệt thiếu file, có file và khác bản đối chiếu. Khi chạy runtime đã cài tại dự án, PRESENT chỉ xác nhận hiện diện. |
| Gate cũ chấp nhận tham chiếu tự khai; verify chủ yếu dựa vào exit code | Gate cũ tiếp tục chỉ dùng tham khảo. Check scanner mới cần JSON đúng định dạng, đúng loại, không có finding và mã thoát thành công. Lỗi, dữ liệu rỗng không hợp lệ hoặc thiếu công cụ chặn kết quả chung. |
| Trust boundary chủ yếu nằm trong hướng dẫn triển khai | trusted_ci.py ràng buộc runtime/policy/output ngoài checkout, commit sạch, quan hệ baseline, hash policy và executable. Report ghi hash nội dung scanner, fingerprint trước/sau và run. Controller phải bảo vệ digest evidence và danh tính người duyệt. |
| State machine chủ yếu là mô tả | Nhật ký SQLite từ chối chuyển bước trái phép, đổi revision hoặc scope giữa lượt, evidence khác task/run/commit và reviewer cùng tên người triển khai ở bước Ready của R2. |
| Installer dùng --upgrade cho mọi file xung đột | Manifest chuẩn của RC5 giới hạn file được thay. Backup trước khi áp dụng, journal theo file, kiểm tra drift trước restore và khóa installer cùng dự án. |

## Giới hạn cần quản trị

- Registry và journal có mô hình người dùng cục bộ đáng tin cậy. ACL, cách ly tài khoản và dịch vụ CI quyết định ai được approve, thay đổi policy, ghi DB hoặc gán danh tính. Trường reviewer/actor là bản ghi danh tính do người vận hành cung cấp. Không có chữ ký số, phân quyền máy chủ hoặc chống quản trị viên sửa DB. Candidate cần ổn định trong lúc stage. Giữ dependency và công cụ bên ngoài trong quy trình duyệt riêng.
- Manifest xác nhận nội dung file được AADD quản lý. Gói khớp hash vẫn cần đọc chỉ thị, giấy phép và dependency. Skill audit dùng tên thư mục, đường dẫn và hash; xung đột ngữ nghĩa, activation của client, junction tùy biến và ACL thực cần kiểm tra ngoài.
- Kiểm JSON xác nhận cấu trúc và kết quả ở các trường được hỗ trợ. Scanner, cấu hình, phạm vi target, độ mới database, rule và tính đầy đủ của adapter vẫn thuộc trách nhiệm người quản trị. Giới hạn đọc report là 16 MB sau khi lệnh kết thúc; runner cần hạn mức dung lượng, CPU và thời gian.
- CI cần controller/worker có phân quyền hệ điều hành thực. Chạy kiểm thử dự án cùng tài khoản có quyền ghi vào evidence hoặc runtime làm mất ranh giới tin cậy. Công cụ không tự tạo môi trường cách ly, branch protection, chữ ký artifact hay quyền release.
- Restore bảo toàn nội dung file, giữ thay đổi người dùng khi có xung đột và có thể để lại thư mục rỗng. ACL tùy chỉnh, thuộc tính NTFS mở rộng, mất điện giữa giao dịch và filesystem mạng chưa được kiểm chứng. Khóa installer chỉ phối hợp các phiên installer.
- Router là luật xác định; mô tả mơ hồ, công nghệ lạ và đổi kiến trúc cần reviewer bổ sung module/risk. Kết quả benchmark chỉ áp dụng cho corpus và cách dựng prompt đã công bố.

Xem [kết quả thực chạy](TEST-REPORT.md) và [bài kiểm thử tại hiện trường](docs/FIELD-TEST.md).

