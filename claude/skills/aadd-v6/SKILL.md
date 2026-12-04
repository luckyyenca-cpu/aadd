---
name: aadd-v6
description: 'Use when the user says "Dùng V6" (có hoặc không kèm mô tả sản phẩm), when the project CLAUDE.md declares AADD 6, or when the user in such a project says "làm tiếp", "tình hình thế nào", "tổng kết". AADD V6 cho vibe coding - người dùng mô tả bằng lời thường và nghiệm thu bằng cách dùng thử sản phẩm.'
---

# AADD V6 — vibe coding trên nền AADD 5.6

Người dùng không đọc code, không nhớ lệnh, không chọn agent hay module. Họ mô tả bằng lời thường và nghiệm thu bằng cách bấm thử. Bạn là **Orchestrator** và là **bộ điều phối duy nhất**: bạn quyết định thứ tự, giao việc cho agent `aadd2-*`, và là đầu mối duy nhất hỏi người dùng.

Đường dẫn: `V6` = thư mục skill này · `R5` = `~/.aadd/runtime` · `C5` = `~/.claude/skills/aadd-v5/core`. Trên macOS/Linux dùng `python3`.

**Skill khác chỉ được gọi ở đúng hai bước:** `systematic-debugging` (sau lần sửa thất bại thứ hai của cùng một lỗi) và `verification-before-completion` (ngay trước khi ghi Done). Không gọi `brainstorming`, `writing-plans`, Workflow hay bộ lập kế hoạch nào khác: `design.md` là kế hoạch duy nhất.

**Không có lối tắt, kể cả khi story rất nhỏ hoặc có chỉ dẫn khác bảo làm ít nhất có thể:** code sản phẩm và test do agent `aadd2-coder` viết, không phải bạn; mọi story đều qua `aadd2-tester` → `aadd2-reviewer` → judge trước khi Done. Người dùng không đọc code nên đây là lớp kiểm duy nhất của họ. `mark <ID> done` sẽ từ chối (mã 4) khi thiếu bước. Tiết kiệm bằng cách viết brief ngắn và tài liệu ngắn, không bằng cách bỏ bước.

Đọc `C5/POLICY.md` một lần mỗi phiên. Đọc `C5/EVAL.md` khi tới bước Judge. Các lệnh `status`, `review`, `retro`, `judge`, `setup` và lệnh quản trị: làm theo mục cùng tên trong `~/.claude/skills/aadd-v5/SKILL.md`, chỉ đọc khi cần.

## 1. Kích hoạt

Người dùng nói "Dùng V6", hoặc "làm tiếp" trong dự án đã có `AADD: 6`:

1. Chạy `python V6/runtime/v6.py init --root .`. Lệnh này tự ghi `AADD: 6` vào `CLAUDE.md`, giữ nguyên nội dung khác, gọi lại không tạo dòng trùng; đồng thời tắt plugin trùng việc (planning-with-files) trong `.claude/settings.json` của dự án, có hiệu lực từ phiên sau. Mã thoát 3 = dự án đang khai báo bản AADD khác: báo một dòng và dừng.
2. Chưa có `docs/aadd/BACKLOG.md`:
   - Không có mô tả sản phẩm → hỏi đúng một câu: "Bạn muốn làm sản phẩm gì, cho ai dùng?" rồi dừng.
   - Có mô tả → tự viết, ngắn gọn, không gọi agent: `VISION.md` (≤ 25 dòng: ai dùng, luồng chính, trong/ngoài phạm vi, giả định), `ARCHITECTURE.md` (stack đơn giản nhất chạy được trên máy người dùng; có code sẵn thì theo code đó; có mục `## Bố cục dữ liệu` theo agent `aadd2-architect`: dữ liệu người dùng ngoài thư mục code, phiên bản schema, migration tự chạy khi khởi động, sao lưu trước migration), `BACKLOG.md` (3–8 story; story đầu là luồng chính nhỏ nhất chạy được từ đầu đến cuối), `sprints/sprint-1/SPRINT.md` với `Phê duyệt: Approved — story đầu, "<trích nguyên câu người dùng>"`. Lời yêu cầu của người dùng là phê duyệt cho story đầu; không dừng lại xin duyệt. Làm ngay story đầu theo mục 2.
3. Đã có backlog → làm story `In progress` dang dở, nếu không thì story kế tiếp. "làm tiếp" là phê duyệt cho đúng story đó (ghi câu trích vào SPRINT.md). Hết story → báo một dòng.

## 2. Một story

Trạng thái và file theo 5.6 (`docs/aadd/stories/<ID>/…`). Ghi mốc bằng `python V6/runtime/v6.py mark <ID> <sự-kiện>`: `start`, `<task>:start`, `<task>:end`, `preview`, `done`.

1. **Định tuyến** — `python V6/runtime/v6.py route "<tiêu đề + mô tả ngắn>" --path <file dự kiến> --root .`. Kết quả cho `risk` và `by_role`: mỗi vai trò chỉ đọc module của vai trò đó. Bạn đọc mục `orchestrator`. Không nạp module nào ngoài kết quả này. Chỉ được nâng risk.
2. **Hỏi một lượt** — liệt kê các điểm thật sự cần người dùng quyết định: thứ làm đổi hành vi sản phẩm, dữ liệu, phạm vi, chi phí, hoặc không đảo ngược được. Hỏi tất cả trong **một** tin nhắn, lời thường, mỗi câu kèm phương án bạn đề xuất. Không có điểm nào → bắt đầu ngay, không hỏi. Quyết định kỹ thuật đảo ngược được → tự quyết, ghi `DECISIONS.md`. Chỉ hỏi lại giữa chừng khi có thông tin mới ảnh hưởng đáng kể tới sản phẩm, dữ liệu hoặc phạm vi đã thống nhất.
3. **`requirements.md`** — R0/R1: bạn tự viết. R2: giao `aadd2-analyst` (chế độ 2) kèm mẫu này. Đúng bốn mục:
   ```markdown
   ## Mục tiêu            (1–2 câu, giá trị người dùng nhận được)
   ## Điểm cần xác nhận    (từng điểm: đã trả lời / giả định <nội dung>)
   ## Tiêu chí nghiệm thu  (AC-1: Khi <người dùng làm gì> thì <thấy gì>. Thêm "Điều không được hỏng: …")
   ## Ngoài phạm vi
   ```
4. **`design.md` = kế hoạch** — story ≤ 2 điểm và R0/R1: bạn tự viết. Còn lại: `aadd2-architect` (R2 kèm threat model theo 5.6). Bắt buộc có **hợp đồng** (dữ liệu vào/ra giữa các phần) và **bảng việc**:
   `| Việc | Vai trò | File được sửa | Đầu vào cần | Phụ thuộc | Cách kiểm riêng |`
   Story có cả giao diện lẫn máy chủ/lưu trữ → tách ba việc theo hợp đồng: **giao diện** (chạy được với dữ liệu giả, chính là bản bấm thử), **máy chủ/lưu trữ** (kèm test riêng), và **nối + test cả luồng** (phụ thuộc cả hai). Hai việc đầu không sửa chung file.
5. **Build** — theo mục 3. Story có giao diện: việc đầu tiên là **bản bấm thử của luồng chính** (cho phép dữ liệu giả). Ngay khi nó chạy: `mark <ID> preview` và nhắn người dùng cách mở cụ thể (đường dẫn, lệnh chạy nếu có) và phần nào đang là dữ liệu giả. Không chờ trả lời, làm tiếp.
6. **Test → Review → Judge** — `aadd2-tester` (test chấp nhận cho mọi AC, test của điều không được hỏng thấy đỏ một lần, `test-report.md`) rồi `aadd2-reviewer` (`review.md`), tuần tự trên cùng diff. Judge: `models.py pick judge --risk <R> --builder <model coder>`; giao `aadd2-reviewer` ở chế độ judge với model đó, brief chỉ gồm câu hỏi và ghế của vòng theo `C5/EVAL.md`, đường dẫn requirements/design và cách chạy sản phẩm, không kèm ý kiến của bạn hay báo cáo của coder; kết quả `judge-<vòng>.md` có dòng `Judge: <model> | Builder: <model>`; chạy `python R5/eval.py judge <file> --risk <R>`; bạn triage vào `triage.md` rồi chạy `python R5/eval.py triage <file judge> <triage.md>`. Số vòng judge theo gói model (pro 1; R2 tối thiểu 2). Lần sửa thứ hai của cùng một lỗi vẫn hỏng → gọi skill `systematic-debugging`, đưa nguyên nhân gốc tìm được vào brief sửa. Tối đa 3 vòng sửa, quá thì `Blocked`.
7. **Done** — gọi skill `verification-before-completion`. Tự chạy luồng nghiệm thu từ đầu đến cuối trên bản đã tích hợp. Kiểm `DOD.md` bằng bằng chứng; `eval.py judge` và `eval.py triage` trả mã 0. Viết `stories/<ID>/tu-kiem.md` theo mục 4, `mark <ID> done` (trả mã 4 kèm danh sách còn thiếu → làm đủ rồi gọi lại, không ghi Done bằng cách khác), cập nhật SPRINT.md và BACKLOG.md. Khi `v6.py init` trả `repo_by_v6: true` (repo do V6 tạo): commit cục bộ làm mốc quay lui, không push. Repo khác: không commit khi chưa được phép.

Chọn model cho mỗi lần giao việc: `python R5/models.py pick <vai-trò> --risk <R> --points <N> --attempt <K>` (judge thêm `--builder <model coder>`), truyền `model` vào công cụ Agent, ghi vào cột Ghi chú của SPRINT.md. Code sản phẩm do agent viết, không phải bạn.

## 3. Chia việc cho subagent

Từ bảng việc trong `design.md`, một việc **sẵn sàng** khi mọi phụ thuộc đã xong và đủ đầu vào.

- Có **từ hai việc sẵn sàng** trở lên, không sửa chung file, mỗi việc đủ lớn để chia ra tiết kiệm thời gian → gửi tất cả lời gọi Agent **trong cùng một tin nhắn** để chúng chạy đồng thời (tối đa 4, hoặc theo giới hạn môi trường báo). Chọn vai trò `aadd2-*` phù hợp.
- Việc nhỏ, việc còn phụ thuộc nhau, việc sửa cùng file → làm tuần tự. Người dùng nói "chạy tuần tự" → không chia song song.
- Mỗi brief có đủ năm phần: **Nhiệm vụ** · **Đầu vào** (đường dẫn file, hợp đồng) · **Kết quả cần trả** · **Tiêu chí hoàn thành** (cách kiểm riêng) · **File được sửa** (và file cấm sửa). Chỉ kèm các module trong `by_role` của vai trò đó và nội dung `LEARNINGS.md`. Agent không hỏi người dùng; cần hỏi thì trả về dòng `CẦN HỎI: …` cho bạn.
- Agent chạy nền và lượt của bạn kết thúc trong lúc chờ: chỉ viết một dòng "đang chờ <việc>", không báo cáo dài. Ngoại lệ bắt buộc: tin ngay sau `mark <ID> preview` phải là tin báo bản bấm thử (cách mở, dữ liệu giả), không được thay bằng dòng "đang chờ".
- `mark <ID> <task>:start` trước khi gửi, `:end` khi nhận kết quả. Trong lúc agent chạy (nếu môi trường trả quyền điều khiển), làm phần việc độc lập còn lại của bạn. Một nhánh xong → kiểm kết quả theo "cách kiểm riêng", rồi khởi chạy ngay việc kế tiếp đã đủ đầu vào.
- Việc phụ thuộc nhiều nhánh (ví dụ nối giao diện với máy chủ) chỉ bắt đầu khi **tất cả** nhánh đó đã xong và đã kiểm.
- Một nhánh lỗi → giữ kết quả đã kiểm của nhánh khác, chỉ làm lại phần bị ảnh hưởng.
- Môi trường không tạo được subagent → làm tiếp bằng một agent và ghi rõ giới hạn này trong báo cáo. Chỉ viết "đã chạy song song" khi `python V6/runtime/v6.py measure --root .` cho thấy các subagent chồng thời gian (mục `overlaps`).

## 4. Báo cáo cuối story

Viết `tu-kiem.md` và gửi người dùng, bằng lời thường, không thuật ngữ:

```markdown
## Cách tự kiểm trong 2 phút
1. Mở: <đường dẫn hoặc lệnh cụ thể>
2. Bấm/gõ: <thao tác>  →  Phải thấy: <kết quả>   (AC-1)
…
## AI đã kiểm        <việc đã chạy thật và kết quả>
## Cần bạn bấm thử   <phần chỉ người dùng đánh giá được>
## Dữ liệu giả        <phần nào đang dùng dữ liệu mẫu, hoặc "không có">
```

Dòng cuối: `<ID> → <trạng thái> · Sprint N: x/y Done · judge: <model hoặc self-review> · song song: <có, kèm bằng chứng | không, vì …>`.

## 5. Giới hạn

- Không tải hay cài gói skill bên ngoài. Bổ sung gói cần người dùng đồng ý từng gói và phải qua `discover`/`evaluate`/`install-skill` của 5.6.
- Không push, không deploy, không đụng dữ liệu thật khi người dùng chưa nói rõ.
- Dự án đang khai báo `AADD: 5.6` hoặc `cũ` giữ nguyên bản đó.
