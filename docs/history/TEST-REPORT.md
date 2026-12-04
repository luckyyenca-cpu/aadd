# Báo cáo kiểm thử · 28/11/2026

| Đối tượng | Môi trường | Kết quả thực chạy |
|---|---|---|
| ZIP RC5 gốc | Windows NT 10.0.26300, Python 3.14.6, Git 2.56.0.windows.3 | 28/28 đạt trước khi sửa |
| Final Candidate | Cùng môi trường Windows | 36/36 đạt, 15,749 giây |
| Final Candidate | Ubuntu WSL2, kernel 6.18.33.2-microsoft-standard-WSL2, Python 3.14.4; mã nguồn trên ổ D được mount | 36/36 đạt, 115,325 giây |
| Migration từ bản cài RC5 | Windows, cài bằng install.py trong ZIP gốc rồi nâng cấp | 76 file ban đầu, 81 file sau nâng cấp; 12 file mới hoặc đổi. Cài lại không có thay đổi. Restore trả lại đủ 76 file và toàn bộ SHA-256 ban đầu. |
| Nội dung kế thừa | Đối chiếu byte từng module và agent với ZIP RC5 | 43/43 module, 10/10 agent giống bản gốc |
| Client | Windows | Codex CLI trả phiên bản 0.171.0-alpha.13.2; chưa chạy story end-to-end. Không tìm thấy Claude Code trên PATH. |

Lệnh chung: `python -B -W error::ResourceWarning -m unittest discover -s tests -v` từ gốc gói, dùng python3 trên Ubuntu. Hai hệ dùng cùng bộ 28 test kế thừa và 8 test bổ sung. Danh sách test và trạng thái từ stdout/stderr nằm ở [Windows](test-evidence/windows.txt) và [Ubuntu WSL2](test-evidence/ubuntu-wsl2.txt).

Các test bổ sung bao gồm vòng đời package hai phiên bản, từ chối sai pin hoặc thiếu duyệt, phát hiện sửa sau cài, dependency của router, xung đột inventory, bảo vệ restore, parser scanner, thu stdout từ tiến trình, pin evidence, state machine và CI với Git repo tạm. Bài CI chạy policy R0 đã pin, xác minh checkout sạch đạt rồi kiểm tra checkout bẩn bị từ chối. Report scanner trong unit test là fixture. Các lỗi I/O, cạnh tranh đồng thời và điểm ngắt do mất điện chưa được kiểm tra toàn diện.

## Benchmark context

Ghép cặp trên sáu tác vụ cố định. Mỗi cặp dùng cùng mô tả, đường dẫn và core/POLICY.md. Baseline nạp toàn bộ 43 module một lần, biến thể nạp module được router chọn, cùng thứ tự sắp xếp và dấu phân cách. Tokenizer byte-pair cục bộ dùng 256 phép gộp học từ core/ADVANCED.md; corpus đánh giá gồm các prompt được dựng trong benchmarks/context.py. Hash corpus huấn luyện và từng prompt nằm trong [kết quả JSON](benchmarks/windows-result.json).

| Tác vụ | Risk | Module chọn | Đầy đủ | Theo router |
|---|---|---:|---:|---:|
| Tài liệu | R0 | 7 | 29.330 | 6.169 |
| Validation | R1 | 14 | 29.331 | 10.729 |
| Phân quyền | R2 | 18 | 29.330 | 13.104 |
| Tiếp nhận skill | R1 | 13 | 29.339 | 11.495 |
| Migration | R2 | 20 | 29.337 | 14.167 |
| Độ trễ | R1 | 12 | 29.330 | 9.460 |
| **Tổng** | | | **175.997** | **65.124** |

Mức giảm gộp là 63,0% theo công thức 1 − tổng routed / tổng full. Hai hệ tạo cùng kết quả JSON sau khi parse, kể cả hash prompt. Phép đo chỉ bao gồm context đầu vào đã mô tả. Chưa đo token hệ thống, tool calls, cache, output, số lần đọc lại, chất lượng giải tác vụ hoặc chi phí nhà cung cấp. Để đo field, giữ nguyên task/baseline/model, chạy từng cấu hình trên bản sao độc lập, ghi usage do client trả về, kết quả nghiệm thu và số lần lặp.

## Chưa kiểm chứng

macOS, Linux native, Python 3.10/3.13, field testing Claude/Codex, scanner thật với rule/database của dự án, CI hosted, branch protection, reviewer và phát hành thật đều chưa được xác nhận. WSL2 là môi trường Linux đã chạy. Chưa có chứng cứ để gắn nhãn Stable.

