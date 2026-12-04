# AADD 5.8

Hướng dẫn có hình: [docs/HUONG-DAN-AADD-5.8.pdf](docs/HUONG-DAN-AADD-5.8.pdf).

Bản 5.8 siết chốt chặn Done: AC phải quan sát được, test bị bớt phải có lý do, thêm mẫu quyền `runtime/claude-settings.json` (deny + hook `guard.py`) để chặn push/cài gói/xóa test/ghi Done sớm ở mức công cụ, và quy tắc dừng khi cùng một lỗi hỏng lần thứ hai. Xem CHANGELOG.

Bản 5.7 thêm nhận diện rủi ro tiếng Việt, chốt chặn Done, báo bản bấm thử sớm, mục "Cách tự kiểm trong 2 phút", và skill `aadd-v6` (nói "Dùng V6" kèm mô tả sản phẩm để bắt đầu dự án mới). Xem CHANGELOG.

Bộ skill và agent cho Claude Code (kèm adapter Codex) để làm phần mềm theo Agile: backlog, sprint, mỗi story đi qua requirements → design → code → test → review → judge → docs. Bản 5.6 đóng 4 phát hiện mức cao của đợt rà soát thứ ba (client của skill, mã AC nguyên vẹn, ba trạng thái review, khôi phục khi mất dữ liệu). Bản 5.5 sửa 5 lỗi của đợt rà soát thứ hai (gỡ skill an toàn hơn, nâng cấp sạch từ các bản 5.x, cổng không bỏ sót dòng kết quả). Bản 5.4 thêm công cụ rà soát skill trùng chức năng với AADD (`skill_dedupe.py`, xem mục Cài đặt). Bản 5.3 sửa 6 lỗi do một đợt rà soát độc lập tìm ra trong suite và scanner (cổng không còn bị một dòng PASS che lỗi, độ phủ chưa xác minh được báo riêng, phạm vi overnight khớp đúng file). Bản 5.2 thêm phân hệ tùy chọn **Verification & Evidence Suite** (xem dưới). Bản 5.1 thêm hai thứ chính: **chọn model cho từng nhiệm vụ** và **tự đánh giá bằng một model khác**, cùng các sửa lỗi từ đợt rà soát bản Final Candidate. Xem [CHANGELOG](CHANGELOG.md) và [đối chiếu với 100x-engineer](docs/SO-SANH-100X.md).

Tên skill vẫn là `aadd-v5` để nâng cấp tại chỗ.

## Cài đặt

Cần Python 3.10 trở lên và Git. Chạy test trong thư mục giải nén trước:

```text
python -B -m unittest discover -s tests
```

**Cho mọi dự án (khuyên dùng).** Cài vào thư mục người dùng một lần, mọi dự án đều thấy skill và agent:

```text
python install.py ~ --no-codex              # xem trước
python install.py ~ --no-codex --apply      # cài thật
python install.py ~ --no-codex --with-suite --apply   # kèm phân hệ kiểm chứng
```

Kết quả: `~/.claude/skills/aadd-v6`, `~/.claude/skills/aadd-v5`, `~/.claude/agents/aadd2-*.md`, `~/.aadd/runtime`, `~/.aadd/modules`. Trong từng dự án chỉ còn `docs/aadd/` do quy trình tạo ra. Bỏ `--no-codex` nếu bạn dùng cả Codex. Trên Windows thay `~` bằng `%USERPROFILE%` (PowerShell: `$HOME`).

**Bắt đầu dự án mới bằng V6.** Mở Claude Code trong một thư mục trống và gõ: `Dùng V6. <mô tả sản phẩm bằng lời thường>`. V6 cần cài ở cấp người dùng (`~`) và cần hai skill `verification-before-completion`, `systematic-debugging` (bộ superpowers). Dự án đã khai báo `AADD: 5.6` hoặc `cũ` trong CLAUDE.md giữ nguyên bản đó. Đã có bản 5.6 trên máy thì thêm `--upgrade`.

**Đã có skill khác cài sẵn?** Sau khi cài, chạy rà soát trùng lặp để không tốn token cho hai bộ làm cùng việc:

```text
python ~/.aadd/runtime/skill_dedupe.py scan --out plan.json        # bảng đề xuất + token ước lượng
python ~/.aadd/runtime/skill_dedupe.py apply --plan plan.json --only 100x   # xem trước
python ~/.aadd/runtime/skill_dedupe.py apply --plan plan.json --only 100x --apply
python ~/.aadd/runtime/skill_dedupe.py restore ~/.aadd/backups/skills-<thời điểm> --apply   # hoàn tác
```

Không có lệnh nào xóa vĩnh viễn: mục bị gỡ được chuyển vào `~/.aadd/backups/`. Skill của plugin chỉ được báo, tắt bằng `/plugin`. Trong Claude Code có thể gọi `/aadd-v5 dedupe`.

**Cho một dự án.** `python install.py ĐƯỜNG_DẪN_DỰ_ÁN --apply`. Bản cài trong dự án thắng bản cài ở cấp người dùng.

**Nâng cấp từ RC5, Final Candidate hoặc 5.1–5.5.** Thêm `--upgrade`. Installer chỉ thay file có SHA-256 đúng bản cũ (`baseline-hashes.json`), dừng khi gặp file bạn đã sửa. Backup nằm ở `~/.aadd/backups/` (đổi bằng `--backup-dir`); khôi phục bằng `python install.py ĐÍCH --restore ĐƯỜNG_DẪN_BACKUP --apply`.

## Bắt đầu

Trong Claude Code, tại thư mục dự án:

```text
/aadd-v5 setup                  chọn gói model (pro, max, ultra) hoặc tự mô tả
/aadd-v5 init <mô tả sản phẩm>  tạo vision, kiến trúc, backlog
/aadd-v5 plan                   lập sprint, chờ bạn duyệt
/aadd-v5 next                   làm một story
/aadd-v5 judge S-004            cho một model khác chấm lại một story
/aadd-v5 status | review | retro
```

## Chọn model theo nhiệm vụ

Trước mỗi lần giao việc, orchestrator chạy `models.py pick` theo vai trò, mức rủi ro, điểm story và số lần sửa, rồi truyền model đó cho agent. Model của phiên chính không bị đổi.

| Vai trò | pro | max | ultra |
|---|---|---|---|
| coder | sonnet | opus | opus |
| architect | opus | opus | fable |
| reviewer | opus | opus | fable |
| judge | opus | fable | fable |
| doc-writer | haiku | haiku | sonnet |

Quy tắc: R2 nâng vai trò quan trọng lên tối thiểu opus; R0 dùng model nhanh; coder sửa tới lần thứ 3 thì nâng một bậc; judge không bao giờ trùng model với coder. Bảng đầy đủ ở `core/MODELS.md`. Các gói là điểm khởi đầu, chưa đo token.

```text
python ~/.aadd/runtime/models.py show
python ~/.aadd/runtime/models.py set --plan max --role doc-writer=sonnet --avoid fable
```

## Tự đánh giá

Mỗi story có ít nhất một vòng judge (pro 1, max 2, ultra 3, R2 tối thiểu 2). Judge ngồi một "ghế" khác nhau mỗi vòng, viết nghi vấn trước khi chạy, mỗi nghi vấn có bằng chứng (lệnh, file hoặc commit) và kết quả; lượt không tìm ra lỗi phải kiểm lại từ ghế khác; "ship được" phải kèm lý do mạnh nhất để không ship đã thử. Builder triage từng phát hiện với lý do kiểm được. `eval.py` từ chối file thiếu hình thức, và story chưa được Done khi chưa qua. Không có model khác thì ghi rõ self-review. Chi tiết ở `core/EVAL.md`.

Test của điều không được hỏng phải được thấy đỏ một lần trên bản sao tạm trước khi được tính.

## Phân hệ tùy chọn: Verification & Evidence Suite (5.2)

Cài thêm bằng `--with-suite`. Thêm skill `aadd-verify` và script ở `.aadd/suite/` (hoặc `~/.aadd/suite/`). Không cài thì lõi giữ nguyên, không tốn thêm token. `aadd-v5` vẫn điều phối; suite chỉ kiểm chứng.

| Thành phần | Công cụ | Ghi chú |
|---|---|---|
| Cổng chất lượng dựa trên bằng chứng | `gate.py story <ID>` | Đọc kết quả lần cuối của từng kiểm tra; chặn khi còn FAIL/NOT_RUN, thiếu AC, thiếu lần đỏ rồi xanh, review chưa APPROVE, judge/triage không qua, ledger hỏng/stale, file logic không có dòng phủ. Mục được miễn, giao diện chưa kiểm và độ phủ chưa xác minh trả `PASS_WITH_GAPS` (mã 3), cần người dùng chấp nhận từng mục |
| Verification ledger | `ledger.py` | `docs/aadd/verify/ledger.tsv`: thuộc tính gắn hash code, stale khi code đổi, phải đỏ một lần trên bản sao có lỗi |
| Formal verification chọn lọc | `modelcheck.py` | Duyệt mọi trạng thái của mô hình nhỏ chạy hàm thật, in chuỗi bước ngắn nhất khi vi phạm; mức exhaustive/bounded |
| Kiểm giao diện Playwright | `ui_check.mjs` | 5 kích thước màn hình, tràn ngang, ảnh hỏng, lỗi console, nút quá nhỏ; cần gói `playwright` của dự án, không tự cài |
| Báo cáo tự động | `report.py sprint <N>` | REPORT.html dựng từ file bằng chứng, hỗ trợ dark mode |
| Overnight có kiểm soát | `overnight.py` | Tối đa 12 giờ, danh sách story và phạm vi cố định (file khớp đúng, thư mục khớp theo thành phần đường dẫn), đếm vòng sửa mỗi story, tự dừng khi hết giờ, đổi nhánh, sửa ngoài phạm vi hoặc có dấu hiệu push; người dùng tự bật `/loop` |

Khi nào bật phần nào (để tiết kiệm token) nằm trong `suite/skill/SKILL.md`. Mặc định chỉ dùng `gate`.

## Lớp tùy chọn khác

`verify.py`, `enforce.py`, `trusted_ci.py`, `state.py`, `packages.py` dành cho dự án có scanner (gitleaks, semgrep, trivy) và CI được bảo vệ. Không có những thứ đó, quy trình story vẫn chạy, kiểm tra thiếu ghi NOT_RUN. Hướng dẫn ở `core/RUNTIME.md` và `docs/FIELD-TEST.md`.

## Giới hạn

- Chưa chạy end-to-end trong một phiên Claude Code thật; mới có unit test (110/110 trên Linux, Python 3.13, kể cả chế độ `-X warn_default_encoding`; chưa chạy trên Windows thật) và một lần chạy `ui_check.mjs` thật với Chromium.
- Claude Code cho chọn model theo từng agent nhưng không cho chọn effort riêng.
- `eval.py` kiểm hình thức của bằng chứng, không chạy lại bằng chứng. Judge cùng hãng vẫn chung một phần điểm mù.
- Hồ sơ các bản RC và Final Candidate nằm trong `docs/history/`.
