"""Đường dẫn của KMG, thêm phần phục vụ ảnh công khai mà ở máy chủ thật do Nginx đảm nhận.

Tệp riêng tư nằm trong kho khác (`PRIVATE_VAULT_ROOT`) và vẫn chỉ mở được qua view có kiểm tra quyền.
"""
from django.conf import settings
from django.urls import path
from django.views.static import serve

from config.urls import *  # noqa: F401,F403
from config.urls import urlpatterns

urlpatterns = [*urlpatterns, path("media/<path:path>", serve, {"document_root": settings.MEDIA_ROOT})]
