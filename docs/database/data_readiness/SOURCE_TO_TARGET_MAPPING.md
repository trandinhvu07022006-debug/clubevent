# Ánh xạ nguồn sang đích

| Nguồn | Đích ghi | Khóa đối chiếu | Xử lý hiện hữu |
|---|---|---|---|
| ORG-STRUCTURE | `organization.Department`, `SkillCategory`, `Skill` | Mã Ban, slug, mã nhóm và mã kỹ năng | Giữ mã và slug canonical. Cập nhật tên/mô tả hoặc thêm kỹ năng theo yêu cầu tường minh. Chặn mã nhóm/kỹ năng thuộc đích khác. |
| ORG-MEMBERS | `accounts.User`, `organization.ClubMembership`, `DepartmentMembership` | Username, email chuẩn, số điện thoại chuẩn, MSSV, mã thành viên | Hồ sơ hiện hữu chỉ cập nhật họ tên, tên hiển thị và trường/đơn vị. Quan hệ Ban, trạng thái và quyền hiện hữu giữ theo workflow nghiệp vụ. |
| ORG-APPOINTMENTS | `organization.Appointment`, qua `appoint_officer` | Tài khoản + chức vụ + Ban + nhiệm kỳ | Khớp dữ liệu thì bỏ qua. Mâu thuẫn phạm vi, thời hạn hoặc vai trò đơn nhiệm thì từ chối. Người phê duyệt xác thực trực tiếp. |
| ORG-SKILLS | `organization.UserSkill` | Tài khoản + mã kỹ năng | Tạo bản tự khai. Cập nhật bản tự khai khi bật quyền. Quyền xác minh đi qua workflow. |
| ORG-HISTORY | `organization.MemberLifecycleEvent` qua service | Tài khoản + loại + Ban + tiêu đề + thời điểm nghiệp vụ UTC | Ghi append-only với hash khóa nguồn. Mâu thuẫn nội dung cùng khóa thì từ chối. |

`organization.Department`, `operations.ClubTask`, `organization.MembershipApplication` là canonical theo D-01. Công việc, tuyển dụng, tài chính, vé, kho tệp và ACL được kiểm kê và diễn tập qua workflows hiện hành. Nguồn thật và quyền cho gói nhập từng nhóm đang `AWAITING_DATA`. Bảng legacy được đối chiếu bằng khóa tường minh khi có nguồn và quyết định riêng.

Tham khảo [manifest nguồn](data_source_manifest.json) và [hợp đồng từng cột](OPERATIONAL_DATA_CONTRACT.md).
