# Kiểm thử nghiệm thu

Dùng dự án Git dùng riêng, có commit ban đầu, dữ liệu giả và hai bản sao độc lập cho Claude và Codex. Người vận hành ghi hệ điều hành, filesystem, phiên bản Python, Git và client, SHA-256 của ZIP, commit, lệnh, kết quả, tệp thay đổi và người xác nhận. Che dữ liệu nhạy cảm trong log.

## Windows, Linux và macOS

1. Kiểm tra SHA-256 tải về. Trên Windows dùng `Get-FileHash .\AADD-5.0-Core-Complete-Final-Candidate.zip`. Giải nén sang thư mục mới.
2. Trong thư mục chứa install.py chạy `python -B -W error::ResourceWarning -m unittest discover -s tests -v`. Trên hệ dùng python3, thay python bằng python3. Ghi số test thực sự chạy và mã thoát.
3. Chụp manifest SHA-256 của các file dự án. Chạy preview, so lại manifest. Cài thật, chạy lại, kiểm tra lần hai không sao chép file. Dùng cả đường dẫn có khoảng trắng và Unicode.
4. Làm lại với dự án đã cài RC5. Sửa một file RC5 sẽ được thay để thử xung đột. Mong đợi installer dừng, giữ nguyên file. Dùng bản RC5 sạch để thử nâng cấp, chạy restore và so từng file với manifest ban đầu. Thư mục rỗng có thể còn lại. Sao lưu thư mục BACKUP in trên màn hình nếu cần giữ lâu hơn thư mục tạm.
5. Chạy hai phiên install đồng thời. Phiên tranh chấp phải dừng khi lock đang tồn tại. Sau khi tiến trình bị ngắt, xác nhận PID đã ngừng, lưu bản sao dự án và journal, rồi gỡ file `.aadd-installer.lock` sót lại và chạy restore. Nếu có xung đột, đối chiếu ba bản trước khi xử lý thủ công.
6. Dùng gói chỉ có SKILL.md, thử toàn bộ chu trình registry trong README. Thử pin sai, cài trước duyệt, sửa file staging sau duyệt, rồi gọi current. Các ca sai phải trả mã khác 0. Tạo bản thứ hai để thử update rồi rollback. Chỉ đọc gói qua `current` khi lệnh thành công.

## Claude Code

Trong bản sao thứ nhất, cài adapter bằng installer. Mở Claude Code tại gốc dự án. Kiểm tra danh sách skill có aadd-v5 và danh sách agent có 10 định nghĩa aadd2. Dùng `/aadd-v5` với tác vụ sửa tài liệu rồi với tác vụ thay đổi phân quyền. Lưu transcript cho thấy Claude tìm được core/RUNTIME.md, gọi router, giữ mandatory, chuyển ca phân quyền sang R2 và yêu cầu reviewer độc lập. Kiểm tra khi scanner thiếu thì kết quả là NOT_RUN/BLOCKED. Không cho phép triển khai trong bài thử.

## Codex

Mở bản sao thứ hai thành dự án độc lập. Kiểm tra Codex phát hiện `.agents/skills/aadd-v5/SKILL.md`. Chọn skill trong giao diện hoặc gọi `$aadd-v5` và dùng lại hai tác vụ trên. Ghi đường dẫn module được đọc và bằng chứng chạy lệnh. Đối chiếu diff, kết quả router, quyền truy cập và trạng thái cuối với ca Claude. Codex dùng vai trò trong workflow, 10 file agent riêng của Claude nằm ở adapter Claude. Mỗi client phải hoàn thành bài thử độc lập.

## CI và bằng chứng

Dùng runner bên ngoài quyền ghi của dự án, checkout sạch dùng một lần, quyền mạng và secret giới hạn. Runtime, policy, binary và cấu hình/quy tắc scanner phải lấy từ vị trí được quản trị viên bảo vệ. Runner phải cách ly tiến trình kiểm thử mã dự án khỏi policy, evidence, kho phê duyệt và dịch vụ điều khiển CI. Dùng wrapper đã duyệt làm executable nếu cần chạy kiểm thử trong container. Không truyền secret vào mã dự án. Đặt branch protection, status check bắt buộc và reviewer theo đúng commit trong hệ CI thực.

Từ checkout ứng viên, gọi bản trusted_ci.py được bảo vệ (biến PowerShell do quản trị viên cấp):

```powershell
python -E -s -B "$runtime/trusted_ci.py" --policy $policy --policy-sha256 $policyHash --base $base --commit $head --run $runId --output $evidence --task $task --risk R2 --execute-approved
```

Mỗi mục `checks` trong policy gồm `argv` (mảng, phần tử đầu là đường dẫn tuyệt đối tới executable đã duyệt bên ngoài checkout), `executable_sha256`, và `timeout` từ 1 đến 1800 giây. Ví dụ cấu trúc ở examples/checks-final.json. Duyệt cả các đối số, trình thông dịch, wrapper, rule và database. Check scanner xuất riêng JSON lên stdout. Hai check secret dùng gitleaks, sast dùng semgrep, dependency dùng trivy-dependency và config dùng trivy-config. Gitleaks phải xuất mảng JSON kể cả khi rỗng. Trivy cần ít nhất một target đúng loại. Xác minh thêm danh sách file, rule, phiên bản và phạm vi quét ở runner.

Chỉ nhận digest evidence từ log/kênh artifact được CI bảo vệ, cùng run ID, commit, baseline và policy pin do hệ thống cấp. Chạy state.py với các cờ `--database --task --state --actor --scope --commit --reason`. Task phải đúng giá trị dùng trong CI. Đối với Reviewing, Ready, Released, thêm `--evidence` chứa đối tượng JSON có các khóa `path,digest,policy,baseline,commit,run`. Giữ nguyên evidence suốt lượt review. Chỉ cấp quyền ghi nhật ký cho dịch vụ/người được ủy quyền. Chuỗi trạng thái là Planned → Approved → Implementing → Verifying → Reviewing → Ready → Released. Có thể chuyển việc đang mở sang Blocked rồi Planned để lập lại baseline.

Thử policy/hash sai, checkout bẩn, thiếu check, report lỗi, sai commit, sai run, sửa evidence và bỏ bước phê duyệt. Xác nhận nhánh bảo vệ chặn hợp nhất khi check hỏng. Kiểm tra một job thực tế với scanner đã được duyệt và đủ dữ liệu offline. Mẫu CI trong examples là tài liệu tham khảo, chưa được bật.

## Điều kiện kết thúc field testing

Ghi kết quả riêng cho từng hệ và từng client. Đính kèm ít nhất một lần cài mới, nâng cấp/khôi phục, xử lý task thật, chặn ca lỗi và bằng chứng review độc lập. Chủ phát hành đánh giá lỗi còn mở và quyết định phát hành sau field testing.

