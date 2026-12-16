# Tổng quan hệ thống Clubevent & KMG AI

**Feature Freeze & System Consolidation đã được Chủ dự án nghiệm thu** tại `aa210d3426d94306d8f09597b1048c699aa05650`. Nhánh hồ sơ tổng hợp là `docs/kmg-feature-freeze`. [Commit nghiệm thu](https://github.com/trandinhvu07022006-debug/clubevent/commit/aa210d3426d94306d8f09597b1048c699aa05650).

**SQL-TASK-06 đã nghiệm thu kỹ thuật** trên Release Candidate `7922824b545db1c17cf6fc442acc29bd36fb299b`. Cơ sở kiểm kê ngày 02/12/2026 và bằng chứng RC gồm CI 4/4 job, 779 test Django được ghi nhận trên mỗi backend. **Production NO-GO** cho tới khi các điều kiện pilot và quyết định phát hành `REL-04` được đáp ứng. [Commit RC](https://github.com/trandinhvu07022006-debug/clubevent/commit/7922824b545db1c17cf6fc442acc29bd36fb299b) · [CI của RC](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46821618964) · [Go/No-Go](../release/PRODUCTION_GO_NO_GO_CHECKLIST.md).

Phạm vi chức năng, kiến trúc, schema và giao diện được đóng băng. Các đề xuất sửa lỗi, giảm dư thừa hoặc tăng nhất quán có bằng chứng chờ quyết định riêng. Chiến lược nghiên cứu KMG AI tiếp tục theo hồ sơ đã duyệt. [Chiến lược nghiên cứu](AI_RESEARCH_STRATEGY.md).

Clubevent phục vụ hai luồng chính. Khách và BTC dùng cổng công khai để tìm sự kiện, đăng ký, thanh toán, check-in và kiểm chứng chứng nhận. Thành viên CLB dùng Workspace để tổ chức nhân sự, giao việc, quản lý hoạt động, tri thức nội bộ, tài chính, đánh giá và cộng tác. Trợ lý KMG cung cấp chỉ dẫn, tra cứu theo phạm vi, hỏi đáp tri thức và hướng dẫn học tập. Nhóm vận hành quản lý chuyển đổi dữ liệu, sao lưu, khôi phục và tác vụ nền.

## Bản đồ nghiệp vụ

```mermaid
flowchart LR
    O[Khách và người dự sự kiện] --> P[Cổng công khai]
    P --> E[Sự kiện vé thanh toán check-in]
    M[Thành viên và cán bộ CLB] --> W[Workspace]
    W --> G[Tổ chức và quản trị]
    W --> X[Nhiệm vụ và hoạt động nội bộ]
    W --> Y[Tài liệu đào tạo đề xuất]
    W --> Z[Cộng tác tài chính đánh giá]
    P --> AI[Trợ lý KMG]
    W --> AI
    AI --> B[Truy vấn nghiệp vụ theo quyền và tri thức được phép]
    S[Vận hành] --> R[Dữ liệu tác vụ nền và khôi phục]
```

## Chỉ mục bàn giao

| Hồ sơ | Cách dùng |
|---|---|
| [Danh mục chức năng](FUNCTION_CATALOG.md) | Tra mã nghiệp vụ, 245 mục định tuyến, lệnh và test đại diện |
| [Ma trận tác nhân và quyền](ACTOR_PERMISSION_MATRIX.md) · [Use case](USE_CASE_SPECIFICATION.md) | Kiểm tra phạm vi từng tác nhân, luồng thành công và từ chối |
| [Kiến trúc](SYSTEM_ARCHITECTURE.md) · [Dữ liệu](DATABASE_DESIGN.md) · [Bảo mật](SECURITY_DESIGN.md) | Đọc cấu hình triển khai, ERD, các ranh giới và ngoại lệ |
| [Kiểm thử](TEST_AND_EVALUATION.md) · [Demo](DEMO_SCENARIOS.md) | Tra bằng chứng CI tại RC và kịch bản kiểm duyệt |
| [Năng lực AI](AI_CURRENT_CAPABILITIES.md) · [Chiến lược](AI_RESEARCH_STRATEGY.md) | Kiểm kê triển khai, mức bằng chứng và trình tự nghiên cứu |
| [Chọn mô hình](AI_MODEL_SELECTION_PLAN.md) · [Quản trị dữ liệu AI](AI_DATA_GOVERNANCE.md) · [Thí nghiệm](AI_EXPERIMENT_DESIGN.md) | Xem điều kiện thực thi, dữ liệu và protocol đánh giá để duyệt |

## Đối chiếu tài liệu cũ

| Mã | Tài liệu và bối cảnh | Cách đọc tại RC |
|---|---|---|
| DOC-D01 | [Báo cáo test cũ](../TEST_REPORT.md) ghi 670 test và 17 test deployment; [kiểm toán RC1](../audit/09_RELEASE_CANDIDATE_READINESS.md) lưu mốc 657 | Các con số thuộc snapshot trước đó. Dùng 779 test Django mỗi backend và 24 test deployment tại baseline hiện tại, kèm skip thực tế. |
| DOC-D02 | [Final Regression](../release/FINAL_REGRESSION_REPORT.md) dẫn `19deeab` và CI `46819768291` | Đây là mốc tích hợp mã của TASK 06. Baseline kiểm kê sau đó là `7922824` và có CI riêng `46821618964`. |
| DOC-D03 | [Kế hoạch hợp nhất nghiệp vụ](../UNIFIED_BUSINESS_SYSTEM_PLAN.md) chốt D-01 | Nguồn chính thức là `organization.Department`, `operations.ClubTask` và `organization.MembershipApplication`. Route, bảng cũ, bridge và ngân sách sự kiện vẫn có mã. Tránh mô tả đã hợp nhất toàn bộ hoặc coi `Expense` là sổ cái. |
| DOC-D04 | [Kiến trúc AI trước đây](../AI_ARCHITECTURE.md), [master plan](../KMG_AI_MASTER_PLAN.md) và [Local LLM readiness](../LOCAL_LLM_READINESS.md) ghi các phase, cấu hình đề xuất và hoạt động dự kiến | Lấy [kiểm kê năng lực](AI_CURRENT_CAPABILITIES.md) làm bằng chứng cho baseline. Voice/pitch/rhythm, benchmark inference thật trên phần cứng và fine-tuning chưa có nghiệm thu. Thời gian router/fallback chỉ mô tả thành phần đã đo. |
| DOC-D05 | [AI known issues](../AI_KNOWN_ISSUES.md) có gợi ý rollback về migration `0007` cho bối cảnh lịch sử | Khi lập kế hoạch rollback RC, dùng [release rollback plan](../release/RELEASE_ROLLBACK_PLAN.md) và bằng chứng DR. Bất kỳ rollback schema hoặc dữ liệu nào cần phê duyệt và diễn tập phù hợp. |
| DOC-D06 | [Ma trận UAT cũ](../UAT_PILOT_MATRIX.md) đánh dấu Playwright BLOCKED và dùng mã UAT-05 cho case sự kiện INTERNAL | Playwright đã chạy trong CI RC. Checklist phát hành cũng dùng UAT-05 cho cổng nghiệm thu đại diện vai trò, cổng này vẫn chờ. Mỗi báo cáo cần ghi ID kèm phạm vi. |

## Phát hiện mã nguồn và đề xuất đưa vào hàng đợi

FRZ-01–04 đang chờ quyết định xử lý của Chủ dự án.

| Mã | Bằng chứng | Đề xuất để ChatGPT xem xét |
|---|---|---|
| FRZ-01 | Gateway chat dùng `evaluate_egress`. Lệnh LLMOps có nhánh submit tùy chọn với HTTP client riêng, nhận bản ghi từ builder export và gọi endpoint tuning. Bảo vệ export và quyền Studio là các lớp khác. Chưa có bằng chứng submit thật tại RC. [Gateway](../../aiassist/egress.py) · [Lệnh pipeline](../../aiassist/management/commands/run_training_pipeline.py) | Ưu tiên rà soát có kiểm soát trước khi xem xét tuning. Đề xuất hoặc vô hiệu hóa lối gửi khi chưa được duyệt, hoặc đặt quyết định egress, manifest/phê duyệt và audit cùng ranh giới trước mọi lần gửi. |
| FRZ-02 | Studio khi duyệt cập nhật lịch sử và trạng thái. Django Admin khai báo có thể chỉnh trực tiếp `approval_status` và `is_active` theo quyền model. Auditing mặc định Django và lịch sử nghiệp vụ có cơ chế ghi khác nhau. [Studio](../../aiassist/views.py) · [Django Admin](../../aiassist/admin.py) | Rà soát danh sách staff có quyền model và so sánh bằng chứng của hai lối duyệt. Đề xuất một luồng phê duyệt hoặc bảo đảm cùng kiểm tra cấp độ, người duyệt và lịch sử trước khi kích hoạt `AI-10`. |
| FRZ-03 | `/congviec/`, tuyển đợt cũ và Workspace tiếp tục hoạt động với nguồn dữ liệu song song. Các bridge cho ban, nhiệm vụ, tuyển dụng có diễn tập đối soát, còn quản lý chi sự kiện có luồng đồng bộ riêng. [Đối soát nghiệp vụ](../../organization/business_consolidation.py) · [Đồng bộ chi phí](../../finance/services.py) | Khi có dữ liệu UAT, đo nơi người dùng tạo/xem bản ghi và kiểm tra trạng thái qua từng luồng. Đề xuất chuẩn hóa chỉ dẫn/liên kết và nguồn báo cáo sau khi xác nhận phụ thuộc. Giữ chức năng hiện tại trong đợt đóng băng. |
| FRZ-04 | Docstring của `can_access_document` mô tả Chủ nhiệm ngoài ACL cần break-glass cho `RESTRICTED`; nhánh hiện hành cho phép Chủ nhiệm hoặc người có quyền quản lý tài liệu mật với tài liệu cấp CLB. [Chính sách hiện hành](../../programs/services.py#L429) | Xác nhận chính sách mong muốn cho hai scope CLB/ban với Chủ dự án. Sau đó cập nhật mô tả và khóa khác biệt bằng ca đối chiếu scope trong phạm vi được duyệt. |

## Điều kiện còn mở

- `UAT-05` chờ đại diện bảy vai trò trên staging. `AI-10` chờ BCN và Ban Chuyên môn duyệt 46 mục tri thức trước khi trình phê duyệt kích hoạt.
- `SQL-TASK-03` ở `AWAITING_DATA`. Pilot backup/off-host, kiểm tra SLA trên hạ tầng thật và quyết định `REL-04` còn chờ.
- Hồ sơ RC lưu trạng thái tại mốc kiểm thử và tích hợp. Kết quả nghiệm thu kỹ thuật và quyết định Production NO-GO hiện hành được ghi ở đầu tài liệu này và trong trạng thái phối hợp. [Hồ sơ RC](../release/RELEASE_CANDIDATE_REPORT.md) · [Trạng thái phối hợp](../AI_DEVELOPMENT_STATE.md).
