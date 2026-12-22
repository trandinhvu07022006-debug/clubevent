# Bảo mật và phụ thuộc | BLOCKED

Ngày 23/12/2026, requirements.txt yêu cầu Pillow>=13.0.0, requirements.lock.txt ghim 13.0.0. pip check đạt. pip-audit quét trực tiếp 9 pin và quét 59 gói trong môi trường chạy đều báo Pillow 13.0.0, CVE-2026-137940. Lượt resolver với -r chỉ liệt kê 4 gói, không gồm Pillow đã có trên PYTHONPATH, nên không dùng kết quả âm tính đó để nghiệm thu.

[Advisory của Pillow](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) xác định lỗi ImageMath với ảnh mode I, ảnh hưởng tới 13.0.0 và ghi bản vá 13.1.0. [PyPI](https://pypi.org/project/pillow/) và JSON release ghi bản mới nhất 13.0.0 khi kiểm tra. Chưa thể chứng minh tính tương thích của bản vá chưa phát hành. Giữ cảnh báo và CI. Không phát hiện tham chiếu ImageMath trực tiếp trong Python của dự án. Không có cơ sở coi rủi ro đã được loại trừ.

Tiếp tục giới hạn kích thước ảnh, định dạng, pixel, thời gian và tài nguyên xử lý. Tránh đưa dữ liệu người dùng vào ImageMath. Khi có release ổn định đã xác minh, cập nhật tối thiểu yêu cầu và pin, chạy lại pip check, audit toàn môi trường, avatar, ảnh sự kiện, QR/PDF, CV và cả hai bộ Django. Không bật xử lý ảnh mới trên production khi chưa qua kiểm định.

## Rà soát phòng vệ

- organization/permissions.py kiểm tra quyền CLB. Các endpoint nhạy cảm trong evaluations/api_views.py và programs/api_views.py dùng api_club_access_required hoặc kiểm tra theo đối tượng. Kiểm thử core.test_internal_api_access, test_secret_guard, test_security_phase2 cùng bộ social, programs và aiassist trong hai lượt Django. Không suy quyền từ menu.
- Redis production được ping qua cấu hình cài đặt. Test không ghi lên Redis đó. Redis riêng xác minh throttle giữa các worker. Khi triển khai vẫn phải giới hạn listener DB và proxy tin cậy. MySQL nghe trên địa chỉ wildcard IPv6 cục bộ, chưa xác minh phạm vi firewall thực tế. Không mở cổng, không thay firewall.
- Profile deploy tạm đặt DEBUG=False, ba khóa ngẫu nhiên tách biệt, host và CSRF origin cụ thể, HTTPS, cookie Secure và HttpOnly, HSTS, URL cache độc lập. check --deploy --fail-level WARNING đạt. Đây là kiểm tra cấu hình giả lập. Không thay khóa, .env hoặc quyền hệ thống.
- Kiểm thử phân quyền tài liệu, attachment chat, ngăn đọc chéo, tài khoản bị hạn chế và quyền AI chạy cách ly. Kết quả hành vi AI chưa xác nhận đầy đủ ở [06](06_AI_DATA_AND_EVALUATION.md). Không kiểm thử tấn công vào hệ thống thật.
