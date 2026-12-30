"""Bộ dữ liệu trình diễn thống nhất: một CLB giả định quanh sự kiện KMG ACOUSTIC NIGHT.

Mọi bản ghi được tạo qua tầng service, theo đúng thứ tự thời gian, nên quyền, nhật ký, thông báo và số
liệu khớp nhau. Tên người là tên hư cấu, email dùng tên miền `.invalid` nên không gửi ra ngoài được.
"""
from .build import Showcase, ShowcaseError, default_show_start

__all__ = ["Showcase", "ShowcaseError", "default_show_start"]
