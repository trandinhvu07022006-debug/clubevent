"""Hướng dẫn đăng ký và lấy vé cho công chúng. Không chứa dữ liệu người dùng hay mã OTP."""
import re

from django.conf import settings

from accounts.services import otp_ttl_text

from .router import prepare_query

GUIDES = {
    'làm sao tạo tài khoản': (
        'Mở Đăng ký, chọn nhóm phù hợp, nhập họ tên, email và mật khẩu. Nhập mã gồm sáu chữ số nhận qua email rồi đăng nhập. Tài khoản mới có quyền Khách.'
    ),
    'tôi có thể dùng gmail riêng không': (
        'Bạn có thể dùng Gmail riêng, không cần chủ demo thêm địa chỉ trước. Hãy dùng hộp thư bạn truy cập được.'
    ),
    'có thể dùng outlook không': (
        'Có thể dùng Outlook hoặc nhà cung cấp khác. Hãy kiểm tra cả thư rác. Việc giao thư tùy thuộc nhà cung cấp.'
    ),
    'tôi chưa nhận được otp': (
        'Kiểm tra địa chỉ và thư rác. Sau ít nhất 60 giây có thể chọn gửi lại nếu còn hạn mức. Nếu nhập nhầm địa chỉ, chọn sửa email.'
    ),
    'otp có hiệu lực bao lâu': (
        f'Mã xác minh có hiệu lực trong {otp_ttl_text()}. Khi mã hết hạn, yêu cầu mã mới trên trang xác minh.'
    ),
    'tôi nhập sai otp': (
        'Mỗi mã cho phép tối đa 5 lần nhập sai. Có giới hạn cộng dồn cho tài khoản. Không chia sẻ mã với người khác.'
    ),
    'tôi muốn gửi lại otp': (
        'Chờ ít nhất 60 giây rồi bấm Gửi lại mã trên trang xác minh. Chỉ mã mới nhất còn hiệu lực sau khi gửi lại thành công.'
    ),
    'tôi muốn sửa email': (
        'Trong lúc chờ xác minh, chọn Sửa email, nhập địa chỉ mới và xác nhận mật khẩu của chính bạn. Kiểm tra thư tại địa chỉ mới.'
    ),
    'quên mật khẩu làm thế nào': (
        'Mở Đăng nhập, chọn Quên mật khẩu và nhập email của bạn. Mở liên kết khôi phục qua HTTPS, đặt mật khẩu mới rồi đăng nhập lại.'
    ),
    'đăng ký xong có trở thành thành viên clb không': (
        'Đăng ký xong bạn có quyền Khách. Để trở thành thành viên CLB hãy nộp đơn tuyển và chờ xét duyệt.'
    ),
    'tôi đăng ký sự kiện thế nào': (
        'Vào Sự kiện, chọn chương trình đang mở đăng ký, chọn loại vé phù hợp rồi xác nhận đăng ký.'
    ),
    'tôi xem vé ở đâu': (
        'Đăng nhập tài khoản đã đặt vé và mở Vé của tôi để kiểm tra trạng thái.'
    ),
    'tôi thanh toán thế nào': (
        'Mở Vé của tôi, xem đơn chờ thanh toán và đối chiếu số tiền cùng nội dung. Đây là demo, không chuyển tiền thật. Đơn được xác nhận thủ công.'
    ),
}


# Cách hỏi thường gặp, viết theo dạng đã bỏ dấu của `prepare_query`.
PATTERNS = (
    (r"(?:quen|mat|dat lai|khoi phuc) (?:mat khau|pass|password)", "quên mật khẩu làm thế nào"),
    (r"(?:khong|chua) (?:nhan|thay|co) (?:duoc )?(?:ma )?(?:otp|ma xac minh)", "tôi chưa nhận được otp"),
    (r"(?:otp|ma xac minh) .{0,15}(?:bao lau|het han|hieu luc)", "otp có hiệu lực bao lâu"),
    (r"(?:nhap )?sai (?:ma )?otp", "tôi nhập sai otp"),
    (r"gui lai (?:ma )?otp", "tôi muốn gửi lại otp"),
    (r"(?:dang ky|tao) tai khoan .{0,15}(?:thanh|la) thanh vien", "đăng ký xong có trở thành thành viên clb không"),
    (r"(?:lam sao|cach|muon) (?:de )?(?:tao|dang ky|lap) (?:tai khoan|nick)", "làm sao tạo tài khoản"),
)


def _guide(name):
    return {"intent": "knowledge", "source": "rules", "text": GUIDES[name],
            "links": [], "meta": {"classification": "PUBLIC"}}


def account_help(question):
    if getattr(settings, "KMG_EMAIL_MODE", "") != "public":
        return None
    key = " ".join(question.casefold().split()).rstrip("?.!")
    return _guide(key) if key in GUIDES else None


def account_faq(question):
    """Cách hỏi tự do, chỉ dùng khi Kho tri thức không có mục phù hợp."""
    text = prepare_query(question)
    if "nguoi khac" in text:
        return None
    return next((_guide(name) for pattern, name in PATTERNS if re.search(rf"\b(?:{pattern})\b", text)), None)
