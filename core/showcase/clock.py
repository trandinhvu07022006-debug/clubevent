"""Chạy nghiệp vụ như thể đang ở một thời điểm khác, chỉ dùng khi dựng dữ liệu trình diễn."""
from contextlib import contextmanager
from datetime import datetime as real_datetime

from django.utils import timezone


class _AnyDatetime(type):
    def __instancecheck__(cls, value):
        return isinstance(value, real_datetime)


@contextmanager
def at(moment):
    """
    `timezone.now()`, `localdate()`, `auto_now_add` và `default=timezone.now` đều trả về `moment`.

    Thay `datetime` bên trong `django.utils.timezone` thay vì thay hàm `now`, vì trường của model giữ
    tham chiếu trực tiếp tới hàm gốc. Tiến trình dựng dữ liệu chỉ có một luồng.
    """
    fixed = moment.astimezone(timezone.get_fixed_timezone(0))

    class Frozen(real_datetime, metaclass=_AnyDatetime):
        @classmethod
        def now(cls, tz=None):
            return fixed.astimezone(tz) if tz else fixed.replace(tzinfo=None)

    previous, timezone.datetime = timezone.datetime, Frozen
    try:
        yield moment
    finally:
        timezone.datetime = previous
