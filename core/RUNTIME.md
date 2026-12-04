# Runtime

Runtime nằm ở `.aadd/runtime` của dự án; nếu cài ở cấp người dùng thì ở `~/.aadd/runtime` (đường dẫn module trong `load` khi đó tương đối với `~/.aadd/`). Trên macOS/Linux dùng `python3` nếu không có `python`.

Từ gốc dự án, dùng `python .aadd/runtime/route.py "mô tả" --path đường/dẫn`. Đọc các module trong trường `load` tương đối với `.aadd/`. Giữ toàn bộ `mandatory`.

Các lệnh discover, evaluate, install-skill và update-skills dùng registry ngoại tuyến. Người quản trị giữ kho riêng ngoài dự án và ngoài các thư mục tự nạp skill. Dùng `packages.py --store KHO stage TÊN PHIÊN_BẢN THƯ_MỤC`, duyệt từng file và dependency, đối chiếu digest, rồi mới approve và install/update. Chỉ dùng thư mục do current trả về sau khi kiểm tra lại. Rollback quay về bản trước của cùng gói. Không tự nạp hook hoặc giải quyết dependency từ mạng.

Trạng thái kỹ thuật dùng state.py trong kho nhật ký do người quản trị giữ. Story trong backlog vẫn theo workflow của adapter. Chỉ chuyển Reviewing/Ready/Released với bằng chứng kiểm thử khớp commit và pin ngoài dự án. Người có quyền phải trực tiếp phê duyệt Approved và Released. Dùng trusted_ci.py từ bản runtime được bảo vệ để tạo evidence. Xem README và hướng dẫn field testing trong bộ phân phối.


Chọn model: `models.py pick <vai-trò> --risk R? [--points N] [--attempt N] [--builder MODEL]` (core/MODELS.md). Kiểm tự đánh giá: `eval.py judge FILE` và `eval.py triage FINDINGS TRIAGE` (core/EVAL.md).

verify.py, enforce.py, trusted_ci.py, state.py và packages.py là lớp tùy chọn cho dự án có scanner (gitleaks, semgrep, trivy) và CI được bảo vệ. Dự án không có các công cụ đó vẫn chạy quy trình story bình thường: kiểm tra thiếu ghi NOT_RUN kèm lý do trong test-report.md, không ghi PASS. Done của story dựa vào test thật, review, judge và triage đã qua eval.py.
