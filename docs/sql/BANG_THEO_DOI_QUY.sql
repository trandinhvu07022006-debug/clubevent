-- Bốn câu truy vấn cho ra đúng nội dung hai trang trong bảng tính quỹ của CLB.
-- Chạy được trên MySQL 8.4 và SQLite. Chỉ đọc, không sửa dữ liệu.
-- Kỳ được lấy là kỳ đang thu mới nhất; đổi phần "ky" nếu cần xem kỳ khác.
-- `finance/test_v8_dues.py` chạy tệp này và so từng dòng với trang web.

-- name: theo_doi_thu_quy
-- Trang "Theo dõi Thu Quỹ": mỗi thành viên một dòng.
WITH RECURSIVE ky AS (
    SELECT id FROM finance_fundperiod WHERE status = 'OPEN' ORDER BY starts_on DESC, id DESC LIMIT 1
), but_toan AS (
    -- Phiếu thu đã duyệt của kỳ, rồi tới các bút toán điều chỉnh nối theo phiếu đó.
    -- Đổi sang số có dấu ngay từ đây: MySQL lấy kiểu cột theo phần đầu, còn bút toán giảm là số âm.
    SELECT g.id AS phieu_id, c.member_id, CAST(g.amount AS SIGNED) AS so_tien, g.transaction_date AS ngay_nop
    FROM finance_membercontribution c
    JOIN ky ON ky.id = c.period_id
    JOIN finance_financialtransaction g ON g.id = c.ledger_transaction_id AND g.status = 'CONFIRMED'
    UNION ALL
    SELECT d.id, b.member_id, CASE d.adjustment_direction WHEN 'CREDIT' THEN CAST(d.amount AS SIGNED) ELSE -CAST(d.amount AS SIGNED) END, NULL
    FROM finance_financialtransaction d
    JOIN but_toan b ON b.phieu_id = d.adjusted_from_id
    WHERE d.status = 'CONFIRMED'
), da_nop AS (
    SELECT member_id, SUM(so_tien) AS so_tien, MAX(ngay_nop) AS ngay_nop FROM but_toan GROUP BY member_id
)
SELECT
    u.full_name AS ho_va_ten,
    CASE WHEN m.is_executive THEN 'Ban Chủ nhiệm' ELSE COALESCE(b.name, 'Chưa có Ban') END AS ban,
    m.amount AS muc_quy,
    COALESCE(n.so_tien, 0) AS da_nop,
    CASE WHEN m.is_exempt OR COALESCE(n.so_tien, 0) >= m.amount THEN 0 ELSE m.amount - COALESCE(n.so_tien, 0) END AS con_thieu,
    CASE
        WHEN m.is_exempt THEN 'Miễn quỹ'
        WHEN COALESCE(n.so_tien, 0) >= m.amount THEN 'Đã nộp đủ'
        WHEN COALESCE(n.so_tien, 0) > 0 THEN 'Nộp một phần'
        ELSE 'Chưa nộp'
    END AS trang_thai,
    n.ngay_nop AS ngay_nop,
    CASE WHEN m.is_exempt THEN m.exempt_reason ELSE m.note END AS ghi_chu
FROM finance_funddue m
JOIN ky ON ky.id = m.period_id
JOIN accounts_user u ON u.id = m.member_id
LEFT JOIN organization_department b ON b.id = m.department_id
LEFT JOIN da_nop n ON n.member_id = m.member_id
ORDER BY m.is_executive DESC, b.display_order, u.full_name, m.id;

-- name: tong_hop_thu_chi
-- Phần đầu trang "Tổng quan & Sổ Thu Chi".
SELECT
    COALESCE(SUM(CASE WHEN g.tx_type = 'INCOME' OR g.adjustment_direction = 'CREDIT' THEN g.amount ELSE 0 END), 0) AS tong_thu,
    COALESCE(SUM(CASE WHEN g.tx_type = 'EXPENSE' OR g.adjustment_direction = 'DEBIT' THEN g.amount ELSE 0 END), 0) AS tong_chi,
    COALESCE(SUM(CASE WHEN g.tx_type = 'INCOME' AND h.code = 'THU-QUY' THEN g.amount ELSE 0 END), 0) AS quy_thanh_vien,
    COALESCE(SUM(CASE WHEN g.tx_type = 'EXPENSE' THEN 1 ELSE 0 END), 0) AS so_khoan_chi
FROM finance_financialtransaction g
JOIN finance_fundcategory h ON h.id = g.category_id
WHERE g.status = 'CONFIRMED';

-- name: so_thu_chi
-- Sổ thu chi, mới nhất trước.
SELECT
    g.transaction_date AS ngay,
    CASE WHEN g.tx_type = 'INCOME' OR g.adjustment_direction = 'CREDIT' THEN 'Thu' ELSE 'Chi' END AS phan_loai,
    h.name AS hang_muc,
    g.title AS noi_dung,
    g.amount AS so_tien,
    COALESCE(p.full_name, l.full_name) AS nguoi_phu_trach,
    CASE WHEN g.receipt <> '' THEN 'Có' ELSE '' END AS anh_chuyen_khoan,
    g.tx_code AS ma_phieu
FROM finance_financialtransaction g
JOIN finance_fundcategory h ON h.id = g.category_id
JOIN accounts_user l ON l.id = g.created_by_id
LEFT JOIN accounts_user p ON p.id = g.handled_by_id
WHERE g.status = 'CONFIRMED'
ORDER BY g.transaction_date DESC, g.id DESC;

-- name: thu_chi_theo_hang_muc
-- Tổng tiền theo từng hạng mục.
SELECT h.code AS ma, h.name AS hang_muc, COUNT(*) AS so_phieu, SUM(g.amount) AS tong_tien
FROM finance_financialtransaction g
JOIN finance_fundcategory h ON h.id = g.category_id
WHERE g.status = 'CONFIRMED' AND g.tx_type <> 'ADJUSTMENT'
GROUP BY h.id, h.code, h.name, h.display_order
ORDER BY h.display_order, h.name;
