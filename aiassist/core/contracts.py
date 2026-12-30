from dataclasses import dataclass
from typing import Any, Mapping, Protocol, Sequence


@dataclass(frozen=True)
class Actor:
    """Người hỏi. Chỉ được dựng từ danh tính và quyền đã xác thực phía máy chủ."""

    user_id: str
    club_id: str
    permissions: frozenset[str]

    def is_valid(self) -> bool:
        """Loại danh tính sai dạng. Việc xác thực vẫn do lớp chuyển đổi chịu trách nhiệm."""
        return (
            type(self.user_id) is str
            and bool(self.user_id.strip())
            and type(self.club_id) is str
            and bool(self.club_id.strip())
            and type(self.permissions) is frozenset
            and all(type(p) is str and bool(p.strip()) for p in self.permissions)
        )


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: Mapping[str, Any]


@dataclass(frozen=True)
class ToolResult:
    name: str
    ok: bool
    data: Any = None
    error: str = ""


@dataclass(frozen=True)
class Message:
    role: str
    content: str


@dataclass(frozen=True)
class ModelReply:
    text: str = ""
    calls: tuple[ToolCall, ...] = ()


class ModelProvider(Protocol):
    def complete(
        self,
        messages: Sequence[Message],
        tools: Sequence[Mapping[str, Any]],
    ) -> ModelReply:
        """Lớp chuyển đổi tự lo kết nối, thời gian chờ, thử lại, hạn mức và khuôn dạng riêng của nhà cung cấp."""
        ...
