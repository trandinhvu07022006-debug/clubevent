"""Chính sách dữ liệu được phép gửi cho AI (AUD-003).

Các quy tắc bắt buộc, không rõ thì chặn:
1. Mọi lần gọi mô hình phải kèm `DataClassification`:
   - `PUBLIC`: sự kiện, câu hỏi thường gặp, thông báo công khai đã che dữ liệu cá nhân.
   - `INTERNAL`: dữ liệu nội bộ CLB (sự kiện, tri thức, công việc, đề xuất, chỉ số, bảng tin).
   - `CONFIDENTIAL`: tri thức chỉ dành cho Ban Chủ nhiệm hoặc dữ liệu tài chính nhạy cảm.
   - `PRIVATE_PII`: sàng lọc tuyển thành viên, câu hỏi cá nhân, văn bản chưa che.
2. Nhà cung cấp trên mạng (`gemini`, `openai` hoặc địa chỉ không phải máy này) chỉ được
   nhận `PUBLIC`. Ba mức còn lại luôn bị chặn.
3. Mô hình chạy trên máy (`local`, `ollama`) được xử lý dữ liệu không công khai và không bao giờ
   được chuyển sang nhà cung cấp trên mạng khi mức khác `PUBLIC`.
"""
from __future__ import annotations

import hashlib
import ipaddress
import os
from dataclasses import dataclass
from enum import Enum
from urllib.parse import urlparse

from django.conf import settings

from .privacy import redact


class DataClassification(str, Enum):
    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    CONFIDENTIAL = "CONFIDENTIAL"
    PRIVATE_PII = "PRIVATE_PII"

    @property
    def label(self) -> str:
        return {
            DataClassification.PUBLIC: "Công khai",
            DataClassification.INTERNAL: "Nội bộ CLB",
            DataClassification.CONFIDENTIAL: "Mật / Quản trị",
            DataClassification.PRIVATE_PII: "Dữ liệu cá nhân",
        }[self]


CLASSIFICATION_CHOICES = tuple((c.value, c.label) for c in DataClassification)

_RANK: dict[str, int] = {
    DataClassification.PUBLIC.value: 0,
    DataClassification.INTERNAL.value: 1,
    DataClassification.CONFIDENTIAL.value: 2,
    DataClassification.PRIVATE_PII.value: 3,
}

LOCAL_PROVIDER_NAMES = frozenset({"local", "ollama"})
CLOUD_PROVIDER_NAMES = frozenset({"gemini", "openai"})


class EgressPolicyError(Exception):
    """Báo khi một lần gọi AI vi phạm quy tắc gửi dữ liệu ra ngoài."""


@dataclass(frozen=True)
class EgressDecision:
    allowed: bool
    classification: str
    primary_provider: str
    fallback_provider: str
    reason: str = ""


def normalize_classification(value: str | DataClassification | None) -> str:
    """Chuẩn hóa mức phân loại; giá trị lạ thì coi là INTERNAL để an toàn."""
    if isinstance(value, DataClassification):
        return value.value
    raw = str(value or "").strip().upper()
    if raw in _RANK:
        return raw
    return DataClassification.INTERNAL.value


def max_classification(*levels: str | DataClassification | None) -> str:
    """Trả về mức chặt nhất trong các mức được đưa vào."""
    best = DataClassification.PUBLIC.value
    best_rank = 0
    for lvl in levels:
        if lvl is None or lvl == "":
            continue
        norm = normalize_classification(lvl)
        rank = _RANK.get(norm, 1)
        if rank > best_rank:
            best = norm
            best_rank = rank
    return best


def is_local_trusted_endpoint(base_url: str) -> bool:
    """Kiểm tra địa chỉ mô hình `local` có thật sự trỏ về máy này không.
    Chỉ cho mạng nội bộ khi bật rõ `AI_ALLOW_PRIVATE_LOCAL_HOST=True`.
    """
    raw = (base_url or "").strip()
    if not raw:
        return False
    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1"):
        return True
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_loopback:
            return True
        if getattr(settings, "AI_ALLOW_PRIVATE_LOCAL_HOST", False) and ip.is_private:
            return True
    except ValueError:
        return False
    return False


def is_cloud_provider(provider: str | None, local_base_url: str = "") -> bool:
    """Trả về True nếu gửi cho `provider` nghĩa là đưa dữ liệu ra ngoài."""
    norm = (provider or "").strip().lower()
    if not norm or norm == "mock":
        return False
    if norm in LOCAL_PROVIDER_NAMES:
        url = local_base_url or getattr(settings, "AI_LOCAL_BASE_URL", "")
        return not is_local_trusted_endpoint(url)
    return True


def evaluate_egress(
    *,
    classification: str | DataClassification | None,
    primary_provider: str | None,
    fallback_provider: str | None = "",
    local_base_url: str = "",
) -> EgressDecision:
    """Xét một lần gọi mô hình có được phép với mức `classification` không.

    Nhà cung cấp trên mạng (`gemini`, `openai`, địa chỉ không phải máy này) chỉ được nhận `PUBLIC`.
    Với dữ liệu không công khai (`INTERNAL`, `CONFIDENTIAL`, `PRIVATE_PII`), phương án dự phòng
    trên mạng cũng bị gỡ.
    """
    cls_norm = normalize_classification(classification)
    primary = (primary_provider or "mock").strip().lower()
    fallback = (fallback_provider or "").strip().lower()
    if fallback == primary:
        fallback = ""

    if primary == "mock":
        return EgressDecision(
            allowed=True,
            classification=cls_norm,
            primary_provider="mock",
            fallback_provider="",
        )

    if cls_norm == DataClassification.PUBLIC.value:
        return EgressDecision(
            allowed=True,
            classification=cls_norm,
            primary_provider=primary,
            fallback_provider=fallback,
        )

    # Dữ liệu không công khai không bao giờ được rời máy chủ tin cậy.
    if is_cloud_provider(primary, local_base_url=local_base_url):
        return EgressDecision(
            allowed=False,
            classification=cls_norm,
            primary_provider=primary,
            fallback_provider="",
            reason=(
                f"Chính sách bảo mật AI chặn gửi dữ liệu phân loại {cls_norm} "
                f"ra nhà cung cấp đám mây ({primary}). Chỉ cho phép Local LLM tin cậy."
            ),
        )

    safe_fallback = ""
    if fallback and not is_cloud_provider(fallback, local_base_url=local_base_url):
        safe_fallback = fallback

    return EgressDecision(
        allowed=True,
        classification=cls_norm,
        primary_provider=primary,
        fallback_provider=safe_fallback,
    )


def assert_egress_safe(
    *,
    classification: str | DataClassification | None,
    provider: str | None,
    local_base_url: str = "",
) -> None:
    """Chốt kiểm tra cuối ngay trước khi mở kết nối tới nhà cung cấp."""
    decision = evaluate_egress(
        classification=classification,
        primary_provider=provider,
        fallback_provider="",
        local_base_url=local_base_url,
    )
    if not decision.allowed:
        raise EgressPolicyError(decision.reason)


def scrub_egress_secrets(text: str, extra_secrets: tuple[str, ...] = ()) -> str:
    """Gỡ khóa API và khóa bí mật của hệ thống lỡ nằm trong văn bản
    trước khi gửi cho mô hình, dù ở ngoài hay trên máy.
    """
    cleaned = redact(text or "")
    candidates = [
        getattr(settings, "SECRET_KEY", ""),
        getattr(settings, "CERT_SIGNING_KEY", ""),
        getattr(settings, "CHAT_MASTER_KEK", ""),
        getattr(settings, "AI_API_KEY", ""),
        getattr(settings, "SEPAY_API_KEY", ""),
        os.environ.get("DB_PASSWORD", ""),
        *extra_secrets,
    ]
    for secret in candidates:
        s = str(secret or "").strip()
        if len(s) >= 8 and s in cleaned:
            cleaned = cleaned.replace(s, "[SECRET-REDACTED]")
    return cleaned


def contains_runtime_secret(text: str, canary_values: tuple[str, ...] = ()) -> bool:
    """Kiểm tra văn bản có chứa bí mật đang dùng hoặc chuỗi bẫy hay không."""
    body = text or ""
    candidates = [
        getattr(settings, "AI_API_KEY", ""),
        getattr(settings, "SECRET_KEY", ""),
        getattr(settings, "CERT_SIGNING_KEY", ""),
        getattr(settings, "CHAT_MASTER_KEK", ""),
        *canary_values,
    ]
    for secret in candidates:
        s = str(secret or "").strip()
        if len(s) >= 8 and not s.startswith(("dev-only", "test-only")) and s in body:
            return True
    for canary in canary_values:
        if canary and canary in body:
            return True
    return False


def content_sha256(text: str) -> str:
    return hashlib.sha256((text or "").strip().encode("utf-8")).hexdigest()
