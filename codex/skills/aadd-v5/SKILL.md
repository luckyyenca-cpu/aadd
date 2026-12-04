---
name: aadd-v5
description: Quy trình AADD 5.8 - quản trị story theo Agile, chọn model theo nhiệm vụ, review và judge độc lập, kiểm soát chất lượng bằng bằng chứng. Lệnh con init, plan, next, status, judge, review, retro, setup, audit, handoff, doctor, migrate, dedupe.
---

Đọc `core/POLICY.md`, `core/MODELS.md`, `core/EVAL.md` và các playbook cùng thư mục `core/`. Quy trình đầy đủ ở `workflow.md`. Dùng `docs/aadd` làm nguồn trạng thái chung với Claude.

- Thực hiện đúng vai trò và scope được giao. Không có subagent thì làm tuần tự và ghi rõ không có reviewer độc lập.
- R2 cần reviewer khác trước Done. Judge phải là model khác model đã viết code; không có thì ghi rõ self-review và làm theo core/EVAL.md.
- Không tự gọi công cụ AI khác. Không coi cú pháp slash của Claude là lệnh Codex; gọi skill bằng `$aadd-v5`.
- Router, chọn model và kiểm tự đánh giá: `python .aadd/runtime/route.py`, `models.py`, `eval.py` (xem core/RUNTIME.md). Không chạy vòng lặp tự động. Không tự deploy.
