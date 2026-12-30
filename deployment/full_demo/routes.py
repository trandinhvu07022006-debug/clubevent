"""Tạo bộ lọc đường dẫn cho Worker từ bảng đường dẫn gốc và các giới hạn của bản trình diễn."""
import os
from pathlib import Path
import json
from django.urls import URLResolver, get_resolver
from .middleware import RESTRICTED


def patterns(nodes, prefix=""):
    for node in nodes:
        path = prefix + str(node.pattern)
        if ("/" + path).startswith(RESTRICTED):
            continue
        if isinstance(node, URLResolver):
            yield from patterns(node.url_patterns, path)
        else:
            yield path


if __name__ == "__main__":
    from .provision import configure_app
    configure_app()
    target = Path(__file__).resolve().parents[1]/"cloudflare/worker/src/full-paths.json"
    target.write_text(json.dumps(sorted(set(patterns(get_resolver().url_patterns))), indent=2)+"\n")
