# AADD 5.8

- Dự án AADD tắt plugin planning-with-files (trùng việc giữ kế hoạch với docs/aadd): `v6.py init` tự ghi `enabledPlugins` vào `.claude/settings.json` của dự án, V5 `init` có bước tương ứng, mẫu `runtime/claude-settings.json` có sẵn khóa này.

Đối chiếu với sáu điểm "đáng học và cần chỉnh" của harness engineering; giữ nguyên quy trình 5.7. Tên skill vẫn là `aadd-v5`.

- **AC quan sát được** (`done.py`): mỗi AC phải ở dạng `Khi … thì …` hoặc Given/When/Then, nếu không thì từ chối Done (mã 4). AC có từ mơ hồ ("nhanh", "đẹp", "ổn"…) không kèm số đo ra ở mục `canh_bao`, không chặn. Agent analyst ghi rõ mẫu.
- **Phát hiện bớt test** (`done.py`): so `git diff --numstat` với BASELINE trong `test/`, `tests/`, `spec/`, `__tests__/`; file test bị xóa hoặc bớt dòng phải có một dòng trong DECISIONS.md chứa ID story và "xóa test". Không có BASELINE hoặc git không đọc được thì bỏ qua (suite đã báo "chưa xác minh độ phủ").
- **Quyền hệ thống thay cho chữ**: `runtime/claude-settings.json` là mẫu `permissions.deny` cho Claude Code (push, reset --hard, --no-verify, cài gói, curl/wget, sửa settings và DOD.md) kèm hook `PreToolUse` gọi `runtime/guard.py`. Hook chặn (mã 2) khi: ghi `Done` cho một story vào SPRINT.md/BACKLOG.md mà `done.py` chưa trả mã 0; lệnh xóa file trong thư mục test; push/reset/--no-verify/rm -rf/cài gói/curl/wget dù viết cách khác (`git  push`, chuỗi lệnh); sửa DOD.md, settings của Claude, `.aadd/`; `python` trần (treo tới hết giờ) và `python -`/heredoc (mã chạy không qua Edit/Write nên lách được các luật trên) — vẫn cho `python file.py`, `-c`, `-m`, `--version`. Dự án quen chạy `python - <<EOF` phải đổi sang viết mã ra file. Hook áp cho cả Bash và PowerShell. Guard chặn sơ suất, không chặn agent cố tình lách (`python -c` hay file `.py` vẫn ghi được file); chốt cuối vẫn là `done.py` và người duyệt. Người dùng tự chép vào `.claude/settings.json`; installer không sửa settings. Codex không đọc file này.
- **Cùng một lỗi hai lần thì dừng** (`next` bước 8): ghi tên test/phát hiện hỏng mỗi vòng; lặp lần hai thì xem lại cách tái hiện, môi trường, giả thuyết trước khi giao sửa; cần đổi yêu cầu/quyền/rủi ro thì Blocked chờ người dùng.
- **Nâng cấp app không mất dữ liệu**: `ARCHITECTURE.md` (V5 qua agent architect, V6 tự viết) bắt buộc có mục `## Bố cục dữ liệu` — code chia tầng, dữ liệu người dùng nằm ngoài thư mục code, phiên bản schema lưu trong dữ liệu, migration tự chạy khi khởi động và chạy lại vẫn an toàn, sao lưu trước migration, từ chối mở dữ liệu mới hơn app. `done.py` chặn Done khi story đổi file `migrations/`, `schema` hoặc `.sql` so với BASELINE (kể cả file mới chưa track) mà dòng `- upgrade …` cuối cùng trong test-report.md không phải PASS. Tester dựng dữ liệu mẫu bản trước, chạy migration, mở bằng app mới, đếm bản ghi, chạy migration lần hai. DOD mặc định thêm hai mục tương ứng.
- **Test-report ghi môi trường**: commit, hệ điều hành, phiên bản runtime — PASS gắn với bản và môi trường đó.
- Test: thêm `tests/test_58.py`, `tests/test_58_guard.py`.

# AADD 5.7

Bổ sung cho vibe coding, giữ nguyên quy trình 5.6. Tên skill vẫn là `aadd-v5`.

- **Nhận diện rủi ro tiếng Việt** (`route.py`, `VI_HIGH`): cụm như "đăng nhập", "tài khoản", "vai trò", "sao lưu", "khôi phục", "thông tin cá nhân", có dấu hay không dấu, khớp nguyên từ, được xếp rủi ro cao. Ví dụ "Rà nâng cấp user.db và sao lưu/khôi phục": R1 → R2.
- **Chốt chặn Done** (`runtime/done.py`): từ chối ghi Done khi thiếu requirements, test-report, review, judge, triage, tu-kiem.md, hoặc khi `eval.py` không qua. Mã 0 = đủ, 4 = thiếu.
- **Báo bản bấm thử sớm**: story có giao diện nhắn người dùng cách mở ngay khi luồng chính chạy được.
- **"Cách tự kiểm trong 2 phút"** (`tu-kiem.md`) cuối mỗi story.
- **Skill mới `aadd-v6`**: lối vào nhanh cho dự án mới. Người dùng nói "Dùng V6" kèm mô tả sản phẩm; AADD tự khởi tạo, viết backlog, làm story đầu không dừng xin duyệt, chia việc độc lập cho subagent chạy song song. Dùng lại route.py, done.py và agent `aadd2-*` của 5.6. Cần cài ở cấp người dùng (`~`) và có hai skill `verification-before-completion`, `systematic-debugging`.
- Adapter Codex lên 5.8: `workflow.md` dựng lại từ skill Claude 5.8 (AC "Khi … thì …", `tu-kiem.md`, `done.py` ở bước Done, quy tắc cùng lỗi hai lần, báo link chạy thử khi có giao diện) và thêm mục "Quy tắc vai trò bổ sung" thay cho file agent (AC, bố cục dữ liệu, kiểm upgrade, môi trường, không xóa test). Codex không có hook: `guard.py` và `claude-settings.json` không áp dụng, chốt cuối là `done.py`.

# AADD 5.6

Đóng 4 phát hiện mức cao của đợt rà soát bản 5.5. Cả 4 kiểm lại trên code đều đúng. Mỗi mục có đúng test hồi quy theo điều kiện đóng.

- **Client của skill.** `client_of()` xét cả đường dẫn nên skill trong `.claude/skills` dưới một thư mục tổ tiên tên `.codex` bị nhận là Codex. Nay client gắn với thư mục gốc đang quét (`.claude/*` là Claude; `.agents/skills`, `.codex/skills` là Codex). Các test phân biệt client chạy cả dưới đường dẫn trung tính và dưới `.codex/workspace`.
- **Mã AC.** Gate tìm AC bằng chuỗi con nên `AC10` làm `AC1` được tính là có. Nay mã AC được so nguyên vẹn, và mỗi AC phải nằm trong ít nhất một dòng của `## Kết quả kiểm tra`; nhắc AC ở chỗ khác không được tính. Chi tiết của gate ghi AC → kiểm tra. Test hồi quy AC1/AC10.
- **Review độc lập.** Thiếu `Builder:`/`Judge:` từng cho `PASS` với `self_review=False`. Nay `eval.py` trả `review`: `independent`, `self-review` hoặc `unverified`. Gate coi `unverified` là khoảng trống (`PASS_WITH_GAPS`). Story R2 (risk từ `--risk` hoặc cột Risk của SPRINT.md, cũng có `eval.py judge --risk R2`) chỉ đạt khi `independent`. Bước judge của `next` yêu cầu orchestrator ghi dòng `Judge: ... | Builder: ...` vào file.
- **Khôi phục.** Mục `moving` mất ở cả nguồn lẫn sao lưu từng bị xếp vào `skipped` rồi báo `applied=True`. Nay đó là lỗi chặn, nêu đường dẫn cần phục hồi, SHA-256 và nơi đã tìm; `restore --apply` dừng. Test riêng giả lập tiến trình chết sau khi xóa nguồn.
- Định dạng test-report: mỗi AC ghi mã trong dòng kết quả (`- e2e: PASS — AC1 AC3, ...`). Đã cập nhật agent tester, skill aadd-verify, `core/EVAL.md`.
- `baseline-hashes.json` thêm bản 5.6. Chu trình cài 5.1–5.5 → nâng lên 5.6 → khôi phục đã chạy lại.
- Test: 110/110 đạt (1 test chu trình nâng cấp bỏ qua khi không có ZIP cũ).

# AADD 5.5

Sửa 5 phát hiện của đợt rà soát bản 5.4. Cả 5 được kiểm lại trên code; 5 đúng, mục 3 đúng một phần (xem dưới). Mỗi mục có test hồi quy.

- **`--only` gõ sai tên từng gỡ tất cả (chặn).** Tên không khớp làm tập chọn rỗng, và tập rỗng bị hiểu là "không lọc". Nay "không truyền `--only`" và "truyền nhưng không khớp" là hai trường hợp riêng; chỉ cần một tên không khớp, hoặc `--only` rỗng, là dừng trước khi tạo thư mục sao lưu.
- **Khôi phục (chặn).** Nhật ký `manifest.json` được ghi (ghi file tạm rồi thay, có fsync) trước mỗi lần chuyển, với trạng thái planned → moving → moved. `restore` kiểm: đường dẫn sao lưu nằm trong đúng thư mục sao lưu, đích là thư mục skill/agent/command ban đầu (không phải CLAUDE.md/AGENTS.md), SHA-256 của bản sao lưu khớp manifest, và kiểm lại hash sau khi đưa về. Mục bị ngắt giữa chừng được báo trong `skipped`. Test giả lập ngắt ở mục thứ hai: khôi phục được, và scan + apply lại gỡ nốt phần còn lại. Đọc được manifest kiểu list của 5.4.
- **Gỡ nhầm skill đang dùng (một phần đúng).** Đúng: bản sao giống nhau của Claude (`.claude/`) và Codex (`.agents/skills`, `.codex/skills`) bị coi là dư; dự án trùng thư mục người dùng làm một đường dẫn được kiểm kê hai lần, và khi đó bản thứ hai bị đề xuất gỡ dù là cùng một thư mục. Nay loại trùng theo đường dẫn vật lý trước, và chỉ coi là bản sao khi cùng client. Skill chung tiền tố chỉ đi theo bộ khi nội dung của nó gọi tới skill chính; không thì `review` (gọi đúng tên bộ trong `--only` là xác nhận). Phần chưa đúng: skill chỉ giống mô tả vốn chưa bao giờ bị đề xuất gỡ, chỉ được liệt kê trong `similar_pairs`.
- **Nâng cấp từ 5.x bị chặn.** Đúng 8 file (15 khi có suite). Thêm hash của 5.1, 5.2, 5.3, 5.4 và 5.5 vào `baseline-hashes.json` (trường `releases`) bằng công cụ mới `tools/release_hashes.py`, chạy trước mỗi lần đóng gói. Đã chạy chu trình cài bản cũ → `--upgrade` lên 5.5 → `--restore` cho cả 4 bản 5.1–5.4, có và không có suite, đối chiếu từng file (`AADD_OLD_ZIPS=... python -m unittest tests.test_55`).
- **Gate bỏ sót dòng kết quả.** Tên kiểm tra được có khoảng trắng. Mọi dòng không trống trong `## Kết quả kiểm tra` phải đúng định dạng; dòng không đọc được bị báo `results-format` (số dòng và nội dung) và chặn PASS.
- Test: 103/103 đạt (1 test chu trình nâng cấp bỏ qua khi không có ZIP cũ).

# AADD 5.4

Rà soát skill trùng lặp để tránh tốn token, theo yêu cầu "rà soát đối chiếu để tránh trùng lặp skill; khó quá thì gỡ skill đã cài để dùng bộ mới".

- `runtime/skill_dedupe.py scan`: tìm skill (`.claude/skills`, `.agents/skills`, `.codex/skills`), agent, lệnh ở cấp dự án và người dùng, và skill của plugin. Với mỗi mục: phạm vi chức năng suy ra từ tên và mô tả (agile, requirements, testing, code-review, judge, chọn model, verification, orchestration, overnight...), mức trùng với phần AADD làm chủ, token ước lượng khi luôn nạp (tên + mô tả) và khi được dùng (cả SKILL.md).
- Đề xuất: `keep` (AADD hiện hành, hoặc bổ sung như docs/devops/security chuyên sâu), `review` (chồng lấn một phần), `disable` (trùng phần lớn), `remove` (bản AADD cũ, bản sao y hệt ở phạm vi khác), `plugin` (chỉ báo, tắt bằng /plugin). Skill phụ của một bộ (ví dụ `100x-status` theo `100x`) đi cùng skill chính. Hai bản `aadd-v5` khác nhau ở user và project được đánh dấu. Cặp skill ngoài AADD có mô tả giống nhau được liệt kê.
- `apply`: mặc định chỉ xem trước. `--apply` chuyển mục được chọn (`--only` nhận ID, tên skill hoặc tên bộ) vào `~/.aadd/backups/skills-<thời điểm>/` kèm manifest SHA-256. Từ chối mục đã đổi từ lúc scan, đường dẫn ngoài thư mục skill/agent/command, CLAUDE.md/AGENTS.md, liên kết, và thư mục sao lưu nằm trong thư mục skill. Không xóa vĩnh viễn.
- `restore <thư mục> --apply`: đưa mọi mục về chỗ cũ, không ghi đè.
- Lệnh `/aadd-v5 dedupe`; module `skill-governance` trỏ tới công cụ mới.
- Thử trên bộ 100x-engineer thật (13 skill) cài cạnh AADD: đề xuất tắt cả bộ 100x, bớt khoảng 1.150 trên 2.400 token luôn nạp (ước lượng).
- Test: 94/94 đạt.

# AADD 5.3

Sửa 6 phát hiện của một đợt rà soát độc lập bản 5.2. Cả 6 được kiểm lại trên code và đều đúng. Mỗi lỗi có test hồi quy.

- **gate.py, kết quả test (cao).** Trước đây chỉ cần một dòng `Kết quả: PASS` ở đâu đó là qua, dù có dòng FAIL hay NOT_RUN. Nay test-report.md có mục `## Kết quả kiểm tra`, mỗi lần chạy một dòng `- <tên>: PASS|FAIL|NOT_RUN|WAIVED|RED — chi tiết`; cổng lấy kết quả lần cuối của từng tên. FAIL, NOT_RUN hoặc RED cuối cùng thì chặn. Cần ít nhất một kiểm tra RED rồi PASS. Thiếu mục này thì chặn.
- **gate.py, khoảng trống (cao).** Trạng thái mới `PASS_WITH_GAPS` (mã thoát 3) cho mục được miễn (WAIVED, cần lý do), giao diện NOT_RUN, judge self-review, và độ phủ chưa xác minh. Chỉ Done khi người dùng chấp nhận từng mục và ghi vào DECISIONS.md.
- **gate.py, độ phủ (cao).** Commit gốc lưu theo story trong `docs/aadd/stories/<ID>/BASELINE` (bước `next` ghi khi story sang In progress), nên `report.py` cũng kiểm được độ phủ. Không có ledger, không có BASELINE hoặc git không đọc được commit gốc → ghi rõ "chưa xác minh độ phủ" thay vì im lặng bỏ qua. File trong `test/` hoặc `tests/` không cần dòng phủ.
- **gate.py, giao diện.** Mỗi mục trong `ui-check.json` phải có `status: ok`.
- **report.py.** Cột bị chặn và cột khoảng trống tách riêng; story `PASS_WITH_GAPS` không được cộng vào số đã qua.
- **overnight.py (cao khi bật).** Phạm vi lưu theo loại: file khớp đúng (`src/a.py` không còn cho phép `src/a.py.bak`), thư mục khớp theo thành phần đường dẫn (`src/sub` không cho phép `src/subway.py`). Từ chối đường dẫn tuyệt đối, `..` và cả dự án. `--max-fix` nay được đếm: lệnh mới `overnight.py fix <ID>`, cộng với số file judge mới và số lần CẦN SỬA trong review.md. Story hết vòng vào `blocked_stories`; hết story thì STOP. File trạng thái từ 5.2 bị dừng, cần start lại.
- **ui_check.mjs (trung bình).** Mỗi trang × kích thước có `status` `ok`/`error` và `reasons`. Không đo được bố cục, không chụp được ảnh, không tải được hoặc 0 phần tử là `error` và làm cả lần kiểm FAIL; trước đây lỗi đo bị đổi thành kết quả rỗng và lỗi chụp ảnh bị bỏ qua.
- **scanner_plan.py (trung bình).** Tìm manifest đệ quy tới độ sâu 3, bỏ qua node_modules, .git, vendor, dist, build, .venv. Thêm `--app-dir` và `"app_dirs"` trong `.aadd/config.json`. Test hồi quy cho `phan-mem/package-lock.json` từ field test 5.0. Mỗi đề xuất có thêm trường `folder`.
- **Encoding (trung bình trên Windows).** Mọi `read_text`/`write_text` trong test, runtime và suite ghi `encoding="utf-8"`; khóa của installer cũng vậy; `subprocess.run` trong test dùng `encoding="utf-8"`; các script in JSON tiếng Việt đặt stdout/stderr UTF-8. Thêm test quét mã nguồn để lỗi không quay lại. Toàn bộ test qua ở chế độ `python -X warn_default_encoding -W error::EncodingWarning`.
- Tài liệu: skill `aadd-verify`, SKILL.md và workflow Codex, agent tester, `core/EVAL.md` cập nhật theo định dạng mới.
- Test: 86/86 đạt.

# AADD 5.2

Thêm phân hệ tùy chọn **AADD Verification & Evidence Suite** (skill `aadd-verify`, script `suite/runtime/`), cài bằng `install.py --with-suite`. Lõi 5.1 không đổi ngoài hai dòng gọi suite khi có (bước Done của `next` và `review`).

- `gate.py`: cổng chất lượng dựa trên bằng chứng cho từng story, `release_authorized` luôn false.
- `ledger.py`: verification ledger (add, waive, red, run, status, cover). Dòng chỉ được tính khi đã đỏ trên bản sao có lỗi ngoài dự án và xanh trên code thật; code đổi thì stale. Lệnh chạy không qua shell, cần `--execute-approved`.
- `modelcheck.py`: kiểm mô hình trạng thái BFS, invariant và liveness (goal), chuỗi bước ngắn nhất, mức exhaustive/bounded. Ví dụ `examples/spec_example.py`.
- `ui_check.mjs`: kiểm giao diện bằng Playwright ở 5 kích thước, ghi `ui-check.json` và ảnh. Không có Playwright thì NOT_RUN.
- `report.py`: REPORT.html cho sprint từ file bằng chứng.
- `overnight.py`: hàng rào cho phiên dài (≤ 12 giờ, phạm vi story/thư mục, phát hiện đổi nhánh, viết lại lịch sử, sửa ngoài phạm vi, dấu hiệu push). Không tự lập lịch.
- `tests/test_suite.py`: 14 test. Tổng 75/75 đạt. Đã chạy `ui_check.mjs` thật với Chromium trên một trang có lỗi cài sẵn: phát hiện tràn ngang, ảnh hỏng, lỗi console, nút 20x20.

# AADD 5.1

So với Final Candidate. Tên skill vẫn `aadd-v5`; nâng cấp bằng `install.py --upgrade`.

## Mới

- **Chọn model theo nhiệm vụ.** `runtime/models.py` (pick, show, plans, set), `core/MODELS.md`, lệnh `/aadd-v5 setup`, module `context-models`. Ba gói pro/max/ultra, cấu hình ở `~/.aadd/config.json` và `.aadd/config.json` (dự án thắng). Nâng theo R2 và số lần sửa, hạ theo R0, judge luôn khác coder, danh sách model tránh dùng.
- **Tự đánh giá.** `core/EVAL.md`, `runtime/eval.py` (judge, triage), lệnh `/aadd-v5 judge`, chế độ judge của `aadd2-reviewer`, module bắt buộc `qa-self-eval` cho R1/R2. Ghế đổi theo vòng, nghi vấn kèm bằng chứng, phát hiện trước khi sửa, recheck khi lượt sạch, "Không ship vì:" trước khi nói ship được, triage có lý do kiểm được, blocker không được hoãn.
- **Test phải đỏ trước.** Tester cài lỗi thật vào bản sao tạm để thấy test của điều không được hỏng thất bại. Có trong DOD mặc định.
- **Nhật ký quyết định** `docs/aadd/DECISIONS.md`; nhận định ghi đo được / suy ra / đoán.
- **Thứ tự ưu tiên chỉ thị** (người dùng > CLAUDE.md/AGENTS.md > skill) và quy tắc "dữ liệu không ra lệnh" trong POLICY.
- **Kiểm vừa sức**: sửa nhỏ làm trực tiếp, không chạy cả quy trình story.
- Module `qa-properties` (sáu thuộc tính cho khối logic: state, transitions, pre/postconditions, invariants, liveness).
- Pre-flight 5 dòng trước mỗi story; dòng cuối lượt ghi model judge hoặc self-review.

## Sửa lỗi

- 10 agent trỏ tới `aadd-v2/core/POLICY.md` (không tồn tại) → trỏ tới `aadd-v5`, ở dự án hoặc `~/.claude`, và chấp nhận policy kèm trong brief.
- Xóa tàn dư tìm-thay trong SKILL.md ("runner không được cung cấp", `-CommitPerStory`, `usage.csv`); sửa `/aadd` → `/aadd-v5`, "Code aadd2-reviewer".
- Bỏ CronCreate/CronDelete/CronList/ScheduleWakeup khỏi orchestrator; một quy tắc duy nhất về chạy tự động.
- Lối nhanh: test rồi mới review, tuần tự.
- SKILL.md viết lại thành một bản duy nhất, bỏ các mục RC3/RC4/RC5 chồng lớp; một mô hình trạng thái story.
- Router: bỏ `key`, `token`, `config`, `package`, `agent` khỏi tín hiệu R2; thêm alias tiếng Việt không dấu và `oauth`, `jwt`, `api key`, `payment`.
- Mô tả agent thu hẹp vào quy trình AADD để Claude không tự gọi ở dự án khác.
- Agent có WebFetch được dặn coi nội dung web là dữ liệu.

## Installer

- Nhận diện cả RC5 và Final Candidate (`baseline-hashes.json` thay `rc5-installed.json`).
- `--no-codex`, `--backup-dir`; backup mặc định ở `~/.aadd/backups/` thay vì thư mục tạm hệ thống.
- Cài ở cấp người dùng bằng `install.py ~`.
- Thông báo lỗi bằng tiếng Việt thay cho traceback; báo rõ khi còn file khóa cũ.

## Kiểm thử

- `tests/test_51.py`: 25 test mới cho models, eval, router, installer và **tính toàn vẹn prompt** (đường dẫn policy, tên skill/agent, tàn dư, 3 bản core giống nhau, catalog, frontmatter).
- 61/61 test đạt. Benchmark context: 46 module, giảm 61,4% so với nạp toàn bộ (mốc cũ, chỉ để so sánh với bản trước).

## Giữ nguyên

Các script verify, enforce, trusted_ci, provenance, state, packages, skill_audit, skill_registry và 43 module cũ (trừ catalog bổ sung 3 module mới).
