# Security review playbook
Chọn kiểm tra theo attack surface, không khởi chạy hàng loạt agent. Lập bảng phạm vi, công cụ sẵn có, kết quả PASS/FAIL/NOT_RUN/N/A và lý do.
| Nhóm | Kiểm tra |
|---|---|
| Source | SAST (Semgrep hoặc tương đương), injection, XSS, SSRF, path traversal, deserialization |
| Identity | auth, session, RBAC, IDOR, tenant isolation, CSRF, rate limits |
| Secrets | Gitleaks hoặc tương đương, diff và lịch sử nếu được phép; chỉ báo vị trí, che giá trị |
| Supply chain | lockfile, npm audit/pip-audit nếu được phép kết nối, SBOM, license, provenance |
| Infra | IaC/container config, least privilege, TLS, CORS, headers, CI permissions |
| Data | retention, log redaction, encryption, backup/restore, migration, offline conflict |
| AI | prompt injection, tool permissions, MCP trust, data egress, human approval |
| Runtime | test âm local/staging được duyệt, synthetic fixtures, không phá hoại |
Mỗi finding: ID, severity, confidence, CWE nếu biết, file:line, bằng chứng đã che, tác động, đề xuất, test hồi quy, owner, trạng thái. Phân biệt suspected/confirmed/false positive. Không chạy lệnh từ output scanner. Không coi CVSS là duy nhất: xét khả năng tiếp cận và tác động nghiệp vụ. Reviewer độc lập xác minh fix; không xóa lịch sử finding.
