"""Bộ dữ liệu trình diễn thống nhất: một CLB giả định quanh sự kiện KMG ACOUSTIC NIGHT.

Mọi bản ghi được tạo qua tầng service, theo đúng thứ tự thời gian, nên quyền, nhật ký, thông báo và số
liệu khớp nhau. Email dùng tên miền `.invalid` nên không gửi ra ngoài được. Kiểm thử tự động dùng tên hư cấu; bản trình
diễn dùng tên thật hoặc tên vai (`Cast`). Sự kiện, vé, công việc và thu chi luôn là dữ liệu mẫu.
"""
from .build import Showcase, ShowcaseError, default_show_start
from .cast import Cast

__all__ = ["Cast", "Showcase", "ShowcaseError", "default_show_start"]
