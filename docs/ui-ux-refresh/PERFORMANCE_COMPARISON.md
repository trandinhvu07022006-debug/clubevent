# Đối chiếu hiệu năng

Thử nghiệm Chromium headless ở loopback, cùng máy, SQLite smoke và AI mock, Sáng, cỡ 390×844 và 1440×900. Với mỗi route và viewport, điều hướng xen kẽ baseline và bản cải tiến 5 lượt mỗi bên. Chặn request ngoài localhost. Thời gian lấy từ Navigation Timing; LCP và layout shift lấy bằng PerformanceObserver. CLS lab cộng shift quan sát được không có thao tác gần đó. Đơn vị thời gian là ms.

| Trang | Viewport | LCP trước → sau | Load trước → sau | CLS lab trước → sau |
| --- | --- | --- | --- | --- |
| Trang công khai | 390 | 250 → 332 | 225 → 314 | 0,018 → 0,018 |
| Trang công khai | 1440 | 296 → 304 | 323 → 304 | 0,084 → 0,096 |
| Tổng quan | 390 | 112 → 132 | 155 → 167 | 0,005 → 0,006 |
| Tổng quan | 1440 | 244 → 228 | 174 → 215 | 0,000 → 0,004 |
| Workspace | 390 | 804 → 816 | 848 → 852 | 0,004 → 0,004 |
| Workspace | 1440 | 780 → 892 | 801 → 942 | 0,017 → 0,014 |
| KMG AI | 390 | 132 → 172 | 110 → 154 | 0,080 → 0,001 |
| KMG AI | 1440 | 132 → 148 | 107 → 128 | 0,001 → 0,002 |
| AI Studio | 390 | 112 → 108 | 133 → 151 | 0,147 → 0,160 |
| AI Studio | 1440 | 104 → 120 | 117 → 150 | 0,013 → 0,009 |

Bảng trên ghi trung vị lượt lab, không kết luận INP và Core Web Vitals ngoài thực địa. Chênh lệch có thể chịu ảnh hưởng các tiến trình kiểm thử chạy trên cùng máy. LCP trung vị cao nhất sau thay đổi là 892 ms. AI Studio 390px có CLS lab 0,160, trên mốc tham chiếu 0,1, và Workspace desktop có load trung vị tăng từ 801 lên 942 ms trong lượt này. Tổng cộng 100 mẫu ghi nhận 0 request tệp âm thanh. Âm thanh giao diện được tạo bằng oscillator, sau opt-in và thao tác chủ động.

| Route và người dùng trên smoke | Số truy vấn trước → sau |
| --- | --- |
| Tổng quan, thành viên | 20 → 23 |
| Workspace, thành viên | 462 → 462 |
| KMG AI, thành viên | 11 → 11 |
| Tổng quan, chủ nhiệm | 25 → 28 |
| Quản trị tổ chức, chủ nhiệm | 43 → 46 |
| AI Studio, admin | 21 → 24 |
| Research Demo, admin | 12 → 15 |

Workspace giữ nguyên số truy vấn trong smoke, nhưng 462 truy vấn là chi phí có sẵn trên bộ dữ liệu này. Gate truy vấn UAT trên fixture gọn vẫn dùng ngưỡng Dashboard 30 và Workspace 45. Hai bộ dữ liệu không suy rộng lẫn nhau. Các tiện ích thực tế phụ thuộc cache, phần cứng, dữ liệu và triển khai.
