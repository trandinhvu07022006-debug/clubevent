"""Readiness probe chỉ trả trạng thái chung, không tiết lộ cấu hình phụ thuộc."""
from uuid import uuid4

from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe


@never_cache
@require_safe
def health(request):
    """Kiểm tra sống của máy chủ: thử đọc cơ sở dữ liệu và ghi rồi đọc bộ nhớ đệm; hỏng thì trả 503."""
    khoa = f"health:{uuid4().hex}"
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            if cursor.fetchone() != (1,):
                raise RuntimeError("Database probe failed")
        cache.set(khoa, "ready", timeout=15)
        if cache.get(khoa) != "ready":
            raise RuntimeError("Cache probe failed")
        cache.delete(khoa)
    except Exception:
        return JsonResponse({"ok": False}, status=503)
    return JsonResponse({"ok": True})
