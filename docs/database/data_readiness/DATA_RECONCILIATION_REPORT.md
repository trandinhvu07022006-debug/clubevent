# Báo cáo đối soát dữ liệu tổng hợp

Smoke, smoke lặp và medium chạy trên ba DB MySQL 8.4.13 tạm khác nhau. Dùng `bootstrap_kmg`, `seed_kmg`, `seed_staging` và seed 2026 qua hàng rào đích cách ly. Dữ liệu và kết quả đều thuộc fixture tổng hợp. Hai lượt smoke cho cùng kết quả đối soát tổng hợp. Số đếm là số thực tế do seeder trả về.

| Chỉ số | Smoke | Medium |
|---|---:|---:|
| Thành viên / khách | 12 / 30 | 40 / 150 |
| Hồ sơ tuyển dụng | 20 | 60 |
| Sự kiện / vé | 6 / 120 | 15 / 600 |
| Điểm danh / công việc | 72 / 40 | 600 / 200 |
| Giao dịch staging / tài liệu staging | 24 / 15 | 80 / 45 |
| Bài đăng / bình luận / tin nhắn | 25 / 80 / 200 | 120 / 500 / 4.000 |
| Thông báo / log | 150 / 300 | 2.000 / 10.000 |
| Dòng template hợp lệ qua hai lượt | 10 | 10 |
| Tạo mới / cập nhật / bỏ qua | 5 / 0 / 5 | 5 / 0 / 5 |
| Dòng ghi đã đối soát nội dung | 5 | 5 |
| Dòng không hợp lệ / trùng bị từ chối trong lô thử lỗi | 1 / 1 | 1 / 1 |
| Dòng hoàn tất bị rollback / dòng đã thử ghi | 1 / 2 | 1 / 2 |
| Dòng còn tồn tại sau rollback | 0 | 0 |
| Giao dịch trong sổ cái | 28 | 84 |
| Đã xác nhận / chờ duyệt / bị từ chối | 18 / 8 / 2 | 64 / 12 / 8 |
| Giao dịch điều chỉnh | 1 | 5 |
| Ca rời CLB / khóa tài khoản / thu hồi quyền / duyệt gia hạn | 1 / 1 / 1 / 1 | 1 / 1 / 1 / 1 |
| Thu / chi / số dư (đồng tổng hợp) | 24.690.000 / 14.490.000 / 10.200.000 | 62.530.000 / 91.380.000 / −28.850.000 |
| Sai lệch sổ cái / vi phạm maker-checker | 0 / 0 | 0 / 0 |
| Tham chiếu file / checksum Vault kiểm tra | 4 / 4 | 4 / 4 |
| File thiếu / sai ACL / FK mồ côi được phát hiện | 0 / 0 / 0 | 0 / 0 / 0 |

Kiểm tra phân quyền xác minh tài khoản nhập mới là MEMBER, chưa xác minh, không có quyền nhóm/trực tiếp và không có mật khẩu sử dụng được. Quyết định bổ nhiệm được tạo qua service và đối soát actor, Ban, chức vụ, nhiệm kỳ cùng ngày kết thúc. Test hồi quy xác minh giữ nguyên quan hệ Ban và quyền của hồ sơ hiện hữu. Diễn tập xác minh quyết định thu hồi quyền và người duyệt gia hạn qua các service nghiệp vụ. Các lớp tài liệu công khai, nội bộ và mật đều có bản ghi trong fixture. Full staging được ghi SKIP theo điều kiện hạ tầng của chỉ thị.

Để chạy lại, tạo DB MySQL 8.4 tạm bắt đầu bằng `test_` trên server loopback riêng; cấu hình biến kiểm thử `KMG_TEST_DB_*` cho tiến trình. Đặt `KMG_TEST_DB_NAME` và `KMG_TEST_DB_TEST_NAME` cùng tên DB tạm. Công cụ kiểm tra danh tính và DB trống trước khi chạy `migrate` trong cùng tiến trình Django test settings. Dùng `KMG_REHEARSAL_SCALE=smoke` hoặc `medium`.

```powershell
python manage.py shell --settings=config.settings_test -c "import runpy; runpy.run_path('docs/database/data_readiness/rehearse.py', run_name='__main__')"
```

Nguồn thật của các nhóm trong manifest đang `AWAITING_DATA`. [Báo cáo nghiệm thu](../../audit/19_SQL_DATA_READINESS_REPORT.md)

## Đối soát DATA-ERR-02 ngày 2026-12-01

Chạy `rehearse.py` trên hai cơ sở dữ liệu MySQL 8.4.13 rỗng, cách ly, seed 2026. Kịch bản cập nhật dùng một hồ sơ tổng hợp hiện hữu có quan hệ CLB, Ban, lịch sử và vai trò. Kịch bản rollback làm sai họ tên dòng đầu sau khi hai dòng đã ghi đủ bản ghi.

| Kết quả đo | Smoke | Medium |
|---|---:|---:|
| Dòng template tạo mới được đối soát / bỏ qua khi chạy lại | 5 / 5 | 5 / 5 |
| Dòng tạo hồ sơ thành viên được đối chiếu theo nhóm trường | 1 | 1 |
| Dòng cập nhật hồ sơ hiện hữu được đối chiếu / bỏ qua khi chạy lại | 1 / 1 | 1 / 1 |
| Nhóm trường sai lệch trong các ca thành công | 0 | 0 |
| Lỗi sau ghi được phát hiện | `CONTENT_MISMATCH`, dòng 2 | `CONTENT_MISMATCH`, dòng 2 |
| Dòng đã ghi bị rollback / bản ghi còn lại của lô lỗi | 2 / 0 | 2 / 0 |

Hồ sơ tạo mới được đọc lại theo các nhóm hồ sơ, định danh chuẩn hóa, liên kết CLB, liên kết Ban và mốc vòng đời. Hồ sơ cập nhật được đọc lại theo các nhóm hồ sơ, liên kết CLB, liên kết Ban, mốc vòng đời và quyền. Ô trường/đơn vị để trống giữ nguyên dữ liệu, còn họ tên và tên hiển thị khớp chuỗi đã bỏ khoảng trắng đầu/cuối. Dữ liệu diễn tập đều là dữ liệu tổng hợp.
