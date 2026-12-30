"""Tiến trình kiểm thử MySQL đã ghim phiên bản cho nhánh V7.3.3."""
from deployment.v732.staging_mysql import main

if __name__ == "__main__":
    main(version="V7.3.3", branch="fix/kmg-v7.3.3-final-production", port=19833)
