---
name: aadd-verify
description: Phân hệ tùy chọn AADD Verification & Evidence Suite - verification ledger, kiểm mô hình trạng thái cho khối logic quan trọng, cổng chất lượng dựa trên bằng chứng cho từng story, kiểm giao diện bằng Playwright, báo cáo HTML sprint, và phiên overnight có giới hạn phạm vi/thời gian/quyền. Dùng cùng skill aadd-v5 khi người dùng gọi /aadd-verify hoặc khi story cần kiểm chứng sâu.
---

# AADD Verification & Evidence Suite

Phân hệ tùy chọn. `aadd-v5` vẫn là điều phối chính: suite không lập kế hoạch, không giao việc, không đổi trạng thái story. Nó chỉ thêm công cụ kiểm chứng và một cổng chặn Done khi thiếu bằng chứng. Mọi quy tắc của `aadd-v5` (POLICY, MODELS, EVAL) vẫn áp dụng.

Script nằm ở `.aadd/suite/` của dự án, hoặc `~/.aadd/suite/` khi cài ở cấp người dùng. Dùng `python3` nếu không có `python`.

Đối số: `$ARGUMENTS`. Không có đối số → in 6 dòng: phần nào đã bật trong dự án này (ledger có dòng nào, story nào có ui-check, có phiên overnight không) và lệnh nên chạy tiếp.

## Khi nào dùng (giữ tiết kiệm token)

Không bật mọi thứ cho mọi story. Mặc định chỉ có `gate`. Thêm phần khác khi story cần:

| Phần | Bật khi |
|---|---|
| `gate story <ID>` | mọi story, ngay trước Done (thay cho kiểm DOD bằng mắt) |
| `ledger` + `modelcheck` | logic có trạng thái hoặc tiền: quy trình duyệt, phân quyền, thanh toán, parser, đồng bộ; mọi story R2 có logic |
| `ui` | story có `ui.md`; dự án đã có Playwright hoặc người dùng duyệt cài |
| `report` | cuối sprint, cùng `/aadd-v5 review` |
| `overnight` | người dùng nói rõ muốn chạy khi vắng mặt |

## `gate story <ID>`

`python .aadd/suite/gate.py story <ID>`. Commit gốc lấy từ `docs/aadd/stories/<ID>/BASELINE` (do `next` ghi khi story sang In progress), hoặc `--base <commit>`. Kiểm: requirements có AC; mỗi AC (so nguyên mã, AC1 khác AC10) xuất hiện trong ít nhất một dòng của mục kết quả; kết quả **lần cuối** của từng kiểm tra trong mục `## Kết quả kiểm tra` (xem dưới), có ít nhất một kiểm tra RED rồi PASS; review cuối là APPROVE; mọi file judge qua `eval.py` (vòng ship cần 8 nghi vấn); vòng judge cuối là holds/fixed; triage đủ; nếu có ledger thì mọi dòng pass, không stale, đã từng đỏ, và mọi file logic đã đổi có dòng phủ (`NO RULE` thì chặn); story có `ui.md` thì cần `ui-check.json` PASS với mọi trang × kích thước `status: ok`, hoặc NOT_RUN có lý do.

Ba kết quả:
- `PASS` (mã 0): đủ bằng chứng.
- `PASS_WITH_GAPS` (mã 3): không có lỗi mở, nhưng còn mục trong `gaps`: kiểm tra được miễn (WAIVED), giao diện NOT_RUN, judge self-review, judge **chưa xác minh** độc lập (file thiếu dòng `Judge: ... | Builder: ...`), hoặc **chưa xác minh độ phủ** (không có ledger, không có BASELINE, git không đọc được commit gốc). Liệt kê từng mục cho người dùng; chỉ ghi Done khi người dùng chấp nhận từng mục, và ghi quyết định vào DECISIONS.md. Không tự chấp nhận thay người dùng, kể cả trong overnight (khi đó story thành Blocked).
- `BLOCKED` (mã 1): quay lại bước tương ứng của `next`, không ghi Done.

Story R2 (lấy từ `--risk` hoặc cột Risk của SPRINT.md): judge phải `independent`, self-review hay unverified đều chặn.

PASS không phải phê duyệt phát hành.

Mục kết quả trong test-report.md, mỗi lần chạy một dòng, ghi thêm chứ không sửa dòng cũ (dòng sau của cùng tên thắng):

```
## Kết quả kiểm tra
- e2e-checkout: RED — cài lỗi vào bản sao, `pytest tests/e2e` 1 failed
- e2e-checkout: PASS — AC1 AC2, `pytest tests/e2e` 12 passed
- perf: WAIVED — không có máy đo trong môi trường này, người dùng chấp nhận ngày 2/12
```

Trạng thái: `PASS`, `FAIL`, `NOT_RUN`, `WAIVED` (cần lý do ≥10 ký tự), `RED` (đỏ có chủ đích khi cài lỗi). Lần cuối FAIL, NOT_RUN hoặc RED đều chặn. Một dòng tổng "Kết quả: PASS" không che được dòng FAIL nào. Tên kiểm tra được có khoảng trắng. Mọi dòng không trống trong mục này phải đúng định dạng (chú thích `<!-- -->` được bỏ qua); dòng nào không đọc được thì cổng báo `results-format` và chặn, để một dòng FAIL viết sai không biến mất. Ghi chú tự do đặt ở mục khác.

## `ledger` — formal verification chọn lọc

Ledger ở `docs/aadd/verify/ledger.tsv`, đi cùng git. Mỗi dòng là một thuộc tính đã kiểm, gắn hash của các file nó phủ; code đổi thì dòng thành `stale`.

1. Trước khi viết hay sửa code logic: `ledger.py cover <file>`. `NO RULE` → bắt đầu quy trình dưới (module `qa-properties`).
2. Viết sáu thuộc tính bằng câu thường trong design.md: state, transitions, preconditions, postconditions, invariants, liveness.
3. Biến chúng thành kiểm tra chạy hàm thật: test thường, property-based test, hoặc một spec cho `modelcheck.py` (duyệt mọi trạng thái của mô hình nhỏ, in chuỗi bước ngắn nhất khi vi phạm; xem `examples/spec_example.py`).
4. Ghi: `ledger.py add INV-split-cents --kind invariant --level exhaustive --files src/split.py --argv '["python","-m","pytest","tests/test_split.py"]'`.
5. Cho nó đỏ: tạo bản sao tạm ngoài dự án (`git worktree add ../tmp-red` hoặc `git archive HEAD | tar -x -C <tạm>`), cài một lỗi thật vào file được phủ, rồi `ledger.py red <ID> --copy <tạm> --execute-approved`. Lệnh phải thất bại; còn xanh nghĩa là kiểm tra không kiểm gì. Xóa bản sao.
6. `ledger.py run --execute-approved` trên code thật, rồi `ledger.py status` phải toàn `ok`.
7. Code không có gì để phát biểu (giao diện thuần, nội dung chữ): `ledger.py waive <ID> --files ... --reason "<lý do cụ thể>"`.

Mức: `exhaustive` (duyệt hết không gian mô hình trong giới hạn), `bounded` (chạm giới hạn, không phải chứng minh), `sampled` (ca chọn hoặc ngẫu nhiên). Báo cáo phải nói đúng mức. Lệnh trong ledger chạy với quyền của bạn: đọc trước khi thêm `--execute-approved`, nhất là ledger từ nhánh của người khác.

## `ui <ID> <url>` — kiểm giao diện bằng Playwright

Chỉ khi dự án đã có gói `playwright` (Node) hoặc người dùng duyệt cài; không tự cài. Chạy dev server của dự án ở nền, rồi:
`node .aadd/suite/ui_check.mjs --url <url> --out docs/aadd/stories/<ID>/ui [--path /trang-khác]`, rồi chép `ui/ui-check.json` lên `docs/aadd/stories/<ID>/ui-check.json`.
Mỗi trang × kích thước có `status` `ok` hoặc `error` kèm `reasons`: không tải được, không đo được bố cục, không chụp được ảnh, hoặc 0 phần tử đều là `error` và làm cả lần kiểm FAIL. Kiểm 5 kích thước (320, 390, 768, 1280, 1920): tràn ngang, phần tử ra ngoài màn hình, ảnh hỏng, lỗi console, mã HTTP lỗi (broken); nút nhỏ hơn 44px trên màn cảm ứng, chữ bị cắt (weak). Mở ảnh chụp và nhìn trước khi kết luận; 0 lỗi trên 0 phần tử không có nghĩa gì. Không có Playwright → ghi `{"status":"NOT_RUN","reason":"..."}` vào ui-check.json. Tắt âm thanh, dừng server khi xong.

## `report <N>` — báo cáo HTML sprint

`python .aadd/suite/report.py sprint <N>` → `docs/aadd/sprints/sprint-<N>/REPORT.html`: từng story với trạng thái, kết quả cổng, judge (có ghi self-review), mục bị chặn và mục khoảng trống tách riêng; số story `PASS_WITH_GAPS` không được cộng vào số đã qua; bảng ledger; ảnh giao diện; quyết định gần nhất; nội dung REVIEW.md. Mọi số đến từ file, không từ trí nhớ. Đưa người dùng đường dẫn file.

## `overnight` — chạy khi vắng mặt, có kiểm soát

Chỉ khi người dùng yêu cầu rõ, kèm thời lượng và danh sách story.
1. Sprint phải `Approved`. Tạo nhánh riêng `aadd/overnight-<ngày>` nếu người dùng cho phép commit.
2. `python .aadd/suite/overnight.py start --hours <≤12> --stories S-4,S-5 --paths src/,tests/ --max-fix 3 --branch <nhánh>`. Phạm vi: đường dẫn tương đối, không có `..`. Mục là file (đang là file, hoặc không có `/` cuối và chưa tồn tại) chỉ khớp đúng file đó, `src/a.py` không cho phép `src/a.py.bak`. Mục là thư mục (có `/` cuối hoặc đang là thư mục) khớp theo thành phần đường dẫn, `src/sub` không cho phép `src/subway.py`. `docs/aadd/` luôn được phép.
3. Bảo người dùng tự chạy `/loop /aadd-verify overnight-step` (bạn không tự lập lịch).
4. `overnight-step`: chạy `overnight.py check` trước tiên. `STOP` → viết báo cáo (`report`), dừng loop, nói lý do. `CONTINUE` → `/aadd-v5 next` cho đúng một story trong `stories` của kết quả (không lấy story trong `blocked_stories`), theo các quy tắc dưới, rồi kết thúc lượt. Mỗi lần quay lại sửa sau test đỏ, review CẦN SỬA hoặc judge broken: chạy `overnight.py fix <ID>` trước. Mã khác 0 (hết `--max-fix` vòng) → story thành Blocked, sang story khác. Số vòng là số lớn nhất của bộ đếm này, số file judge mới và số lần CẦN SỬA trong review.md, nên quên gọi `fix` vẫn bị đếm. Hết story còn được sửa → `check` trả STOP.
5. Khi vắng mặt: không hỏi, chọn cách hiểu hợp lý nhất và rẻ nhất để hoàn tác, ghi DECISIONS.md với bằng chứng `đoán`; việc cần người dùng quyết định → Blocked, sang story khác. Cấm: push, deploy, cài package/công cụ, gọi dịch vụ trả phí, gửi dữ liệu ra ngoài, sửa CLAUDE.md/AGENTS.md, đổi cấu hình model, xóa file ngoài phạm vi. Quy tắc của người dùng cấm điều quy trình cần → chọn cách hiểu chặt hơn, ghi lại, đưa lên đầu báo cáo.
6. `overnight.py check` tự dừng khi hết giờ, đổi nhánh, viết lại lịch sử, sửa file ngoài phạm vi, mọi story đã hết vòng sửa, hoặc thấy commit của phiên trên remote. Đây là hàng rào phát hiện, không phải sandbox: quyền thật nằm ở cấu hình permission của Claude Code (nên bật `deny` cho `git push` và lệnh cài đặt trong phiên overnight).
7. Sáng hôm sau: báo cáo HTML, danh sách quyết định đã tự đưa ra, story Blocked kèm câu hỏi.
