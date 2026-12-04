# Tự đánh giá và judge

Model viết code mang theo điểm mù của chính nó. Vì vậy mỗi story được một model khác chấm (judge). Khi không có model khác, chính model đó tự phản biện theo quy trình dưới đây và ghi rõ là self-review. Không bao giờ ghi rằng một model khác đã xem khi điều đó không xảy ra.

## Câu hỏi của mỗi vòng

> Phân tích thay đổi này. Nó có đúng không? Có tốt không? Hãy khắt khe. Giả định là nó sai, rồi tìm ra vì sao.

## Quy tắc

1. **Commit hoặc chốt diff trước.** Thứ đang được chấm không được đổi trong lúc chấm.
2. **Đổi ghế.** Dòng `Seat:` ngay dưới tiêu đề. Cho tới khi viết xong phát hiện, bạn là người đó: không viết code này, không nợ người viết điều gì. Hai lượt liền nhau không dùng cùng ghế.
3. **Đọc như người lạ.** Đọc requirements.md, design.md, diff, sản phẩm đang chạy, kết quả test. Không dựa vào báo cáo của coder, commit message hay ghi chú quyết định để kết luận "ổn".
4. **Nghi trước, thử sau.** Viết ít nhất 5 nghi vấn (8 ở vòng ship) trước khi chạy gì. Mỗi nghi vấn là một câu có thể sai: "bấm Lưu hai lần nhanh tạo hai bản ghi".
5. **Bằng chứng từ chính lượt này.** Mỗi nghi vấn kết thúc bằng `Proof:` (lệnh trong backtick và kết quả, đường dẫn file, hoặc commit) và `Result: holds` hoặc `Result: broken`. "Tôi nhớ đã xử lý" không phải bằng chứng. Số liệu thì kiểm bằng đường thứ hai: tính tay hoặc script riêng không dùng chung code.
6. **Phát hiện trước, sửa sau.** Viết xong toàn bộ file với mức độ, rồi mới triage, rồi mới sửa.
7. **Lượt sạch là đáng ngờ.** Không tìm ra lỗi thì thêm `## Recheck` với `Seat:` khác và ít nhất 3 nghi vấn khó hơn. Chỉ khi recheck cũng sạch mới được `Verdict: holds`.
8. **"Có" là chữ khó nhất.** Trước khi ghi `Ready to ship: yes`, thử hoàn thành câu "Không ship vì: ...". Nếu lý do đó tái hiện được thì câu trả lời là no. Ghi dòng `Không ship vì:` cùng lý do mạnh nhất đã thử và vì sao nó không đứng vững.

## Ghế theo lượt

| Lượt | Ghế |
|---|---|
| Thiết kế | chủ sản phẩm đọc design.md vào ngày thứ hai, muốn một thứ khác |
| Code, vòng 1 | kỹ sư trực sự cố, bị gọi dậy khi nó hỏng, không viết nó |
| Code, vòng 2 | tester được trả tiền theo mỗi bug, bắt đầu bằng đầu vào không ai ngờ |
| Giao diện | người lạ trên điện thoại chậm, có 10 giây, không đọc hướng dẫn |
| Bảo mật (R2) | kẻ tấn công có tài khoản hợp lệ và đọc được mã nguồn |
| Ship | người phải ký tên chịu trách nhiệm, biết rõ lựa chọn thay thế tốt nhất |

## Mẫu file `docs/aadd/stories/<ID>/judge-<vòng>.md`

Dòng `Judge: <model> | Builder: <model>` là bắt buộc: đó là bằng chứng duy nhất cổng đọc được về độ độc lập. Có đủ và khác nhau là `independent`; trùng là `self-review` (phải ghi chữ self-review); thiếu một trong hai là `unverified`. `self-review` và `unverified` chỉ được Done khi người dùng chấp nhận; story R2 cần `independent`.

```markdown
# Judge: S-004 vòng 1 (code)
Seat: kỹ sư trực sự cố, không viết code này
Judge: opus | Builder: sonnet

## Suspicions
- S1 Tổng tiền làm tròn sai khi chia 3. Proof: `python -m pytest tests/test_split.py -k thirds` 4 passed. Result: holds
- S2 Gửi form hai lần tạo hai đơn. Proof: `node scripts/double-submit.mjs` in ra 2 đơn. Result: broken
- S3 ... (ít nhất 5)

## Findings
- F1 [major] Gửi hai lần tạo hai đơn (S2). Kịch bản: bấm Gửi hai lần trong 300 ms.

## Fixes
- S2 sửa ở a1b2c3d, `node scripts/double-submit.mjs` giờ in ra 1 đơn.

Verdict: fixed
Ready to ship: no
```

Mức độ: `blocker` (chặn Done), `major`, `minor`, `nit`. Phát hiện không ghi mức độ được coi là blocker.

## Triage `docs/aadd/stories/<ID>/triage.md`

Mỗi phát hiện một dòng, lý do chỉ tới thứ kiểm được (commit, file, `lệnh`, con số):

```text
F1 accept. sửa ở a1b2c3d, test tests/test_order.py::test_double_submit
F2 reject. nút ẩn trên tablet theo ui.md mục 3, ảnh docs/aadd/stories/S-004/tablet.png
F3 defer. cần backend mới, đã thêm S-019 vào BACKLOG.md
```

- Chấp nhận khi bằng chứng của judge đứng vững trên lần chạy của bạn. Sửa nguyên nhân.
- Từ chối chỉ khi có bằng chứng của bạn. Trước khi từ chối, viết lập luận mạnh nhất rằng judge đúng.
- Hoãn chỉ khi chi phí vượt mức người dùng chấp nhận, nêu chi phí. Blocker không được hoãn.
- Từ chối quá nửa thì đọc lại: lỗi hay gặp là tự bảo vệ code của mình.

## Kiểm bằng máy

```text
python .aadd/runtime/eval.py judge docs/aadd/stories/S-004/judge-1.md
python .aadd/runtime/eval.py triage docs/aadd/stories/S-004/judge-1.md docs/aadd/stories/S-004/triage.md
```

Mã thoát khác 0 thì story chưa được Done. Công cụ chỉ kiểm hình thức (đủ nghi vấn, có bằng chứng, broken đã sửa hay còn mở, judge khác builder), không chạy lại bằng chứng. Người duyệt vẫn đọc file.

## Đánh dấu nhận định

Trong test-report.md, review.md và báo cáo cuối, mỗi nhận định quan trọng ghi một trong ba: `đo được` (có lệnh và kết quả), `suy ra` (từ bằng chứng gián tiếp), `đoán`. Báo cáo cuối chỉ nêu điều `đo được` như sự thật.

## Test phải đỏ trước khi được tính

Test cho điều không được hỏng của story phải được thấy thất bại một lần: cài một lỗi thật vào bản sao tạm (ví dụ `git worktree add` hoặc `git archive HEAD` ra thư mục tạm), chạy test, thấy đỏ với thông báo nêu đúng lỗi, rồi bỏ bản sao. Test vẫn xanh khi có lỗi là test không kiểm gì. Ghi lệnh và kết quả đỏ vào test-report.md, trong mục `## Kết quả kiểm tra`: một dòng `- <tên>: RED — <lệnh, lỗi đã cài>`, sau đó `- <tên>: PASS — <lệnh>` trên code thật.
