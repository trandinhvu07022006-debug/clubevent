"""Đọc hồ sơ quyền một lần cho mỗi lượt xem trang."""
from .permissions import read_scope


class ReadScopeMiddleware:
    """
    Chỉ áp dụng cho GET/HEAD: trong lúc dựng một trang, nhiệm kỳ, ủy quyền và Ban của một người không
    đổi nên không cần hỏi lại cơ sở dữ liệu theo từng dòng.

    Mọi yêu cầu ghi vẫn đọc trực tiếp ở từng bước kiểm tra, và lượt xem kế tiếp luôn đọc lại từ đầu,
    nên thu hồi quyền vẫn có hiệu lực ngay ở yêu cầu tiếp theo.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method not in ("GET", "HEAD"):
            return self.get_response(request)
        with read_scope():
            return self.get_response(request)
