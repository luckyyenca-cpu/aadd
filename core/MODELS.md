# Chọn model cho từng nhiệm vụ

Orchestrator chọn model cho mỗi lần giao việc cho agent, theo vai trò, mức rủi ro, độ lớn story và số lần sửa. Model của phiên chính không bị đổi.

## Cách dùng

Trước mỗi lần gọi agent, chạy:

```text
python .aadd/runtime/models.py pick coder --risk R1 --points 3 --attempt 1
python .aadd/runtime/models.py pick judge --risk R2 --builder sonnet
```

Lấy trường `model` và truyền vào tham số `model` của công cụ Agent (`haiku`, `sonnet`, `opus` hoặc `fable`). Ghi model đã dùng vào cột Ghi chú của SPRINT.md và vào dòng `Judge:` / `Builder:` của file judge. Khi `self_review` là true, vòng judge chạy theo core/EVAL.md và ghi rõ "self-review".

Nếu không chạy được Python, dùng bảng gói bên dưới và các quy tắc nâng/hạ bằng tay.

## Thiết lập: `/aadd-v5 setup`

Hỏi người dùng đúng một câu:

```text
Bạn đang dùng gói nào? Chọn một, hoặc viết theo ý bạn.

pro    Sonnet viết code, Opus thiết kế và chấm. Tiết kiệm, 1 vòng judge.
max    Opus viết code, Fable chấm. 2 vòng judge.
ultra  Opus/Fable cho hầu hết vai trò. 3 vòng judge.

Hoặc ví dụ: "coder dùng opus, judge dùng fable, tài liệu dùng haiku, tránh fable".
```

Rồi ghi bằng `python .aadd/runtime/models.py set --plan max` (mặc định cho mọi dự án, lưu ở `~/.aadd/config.json`), thêm `--scope project` để chỉ áp dụng cho dự án này (`.aadd/config.json`). Vai trò cụ thể: `--role coder=opus --role doc-writer=haiku`. Bỏ một vai trò về mặc định của gói: `--role coder=clear`. Model không muốn dùng: `--avoid fable`. Hiển thị lại bằng `models.py show`, tối đa một dòng mỗi vai trò, bằng lời thường.

## Bảng gói (điểm khởi đầu, chưa đo token)

| Vai trò | pro | max | ultra |
|---|---|---|---|
| analyst | sonnet | sonnet | opus |
| architect | opus | opus | fable |
| ux-designer | sonnet | sonnet | opus |
| coder | sonnet | opus | opus |
| tester | sonnet | sonnet | opus |
| reviewer | opus | opus | fable |
| judge | opus | fable | fable |
| doc-writer | haiku | haiku | sonnet |
| devops | sonnet | sonnet | opus |
| researcher | haiku | sonnet | sonnet |
| quick (việc nhỏ) | haiku | haiku | sonnet |
| Trần (model mạnh nhất) | opus | fable | fable |
| Số vòng judge mặc định | 1 | 2 | 3 |

## Quy tắc nâng và hạ (chỉ áp dụng khi người dùng không ghim model cho vai trò đó)

- **R2:** architect, coder, reviewer, judge tối thiểu opus nếu trần cho phép.
- **R0:** coder, tester, doc-writer, researcher dùng model `quick`.
- **Story R1 ≤ 1 điểm:** doc-writer và researcher dùng model `quick`. Coder không bị hạ.
- **Sửa lần thứ 3 trở đi:** coder nâng một bậc (không vượt trần). Hai lần sửa thất bại cùng model nghĩa là model đó đang mắc kẹt.
- **Judge khác builder:** judge không bao giờ dùng cùng model với coder đã viết story. Trùng thì đổi sang model mạnh hơn trong trần, không có thì yếu hơn (tối thiểu sonnet). Không còn model nào thì là self-review.
- Model trong danh sách `avoid` bị cảnh báo; chọn lại bằng tay.

## Giới hạn

- Công cụ Agent của Claude Code nhận model theo tên họ (`haiku`, `sonnet`, `opus`, `fable`), không nhận mức effort riêng cho từng agent. Effort theo phiên chính.
- Gói và hạn mức thuộc về người dùng; công cụ không phát hiện gói. Khi gói không có model được chọn, dùng model gần nhất thấp hơn và nói một dòng.
- Judge cùng hãng (ví dụ Fable chấm Opus) vẫn chung một phần điểm mù. Judge khác hãng mạnh hơn nhưng cần công cụ dòng lệnh riêng; AADD không tự cấu hình.
