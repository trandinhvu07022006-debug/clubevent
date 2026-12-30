"""Permission-aware navigation for the authenticated shell."""

from django import template

from aiassist.music_coach.views import enabled as music_coach_enabled
from aiassist.views import _has_studio_access, music_research_enabled
from organization.permissions import PermissionEngine
from pages import navigation

register = template.Library()


def access_for(user, *, club_access, assigns, payments, reviews=False, preloaded=None, studio=None):
    """Quyền dùng cho menu, nút Tạo nhanh và trang tìm kiếm."""
    preloaded = preloaded or PermissionEngine.preload_actor_permissions(user)
    if studio is None:
        studio = club_access and _has_studio_access(user, _preloaded=preloaded)
    return navigation.Access(user, club_access=club_access, assigns=assigns, reviews=reviews, payments=payments, studio=studio,
                             research=studio and music_research_enabled(), preloaded=preloaded)


@register.simple_tag(takes_context=True)
def kmg_navigation(context, user, club_access):
    if user.is_locked:
        return {}
    access = access_for(user, club_access=club_access, assigns=bool(context.get("can_assign")),
                        reviews=bool(context.get("can_review_applications")),
                        payments=bool(context.get("handles_payments")),
                        preloaded=context.get("actor_permission_inputs"), studio=context.get("can_open_studio"))
    match = getattr(context.get("request"), "resolver_match", None)
    view_name = match.view_name if match else ""
    return {
        "music_coach": music_coach_enabled(),
        "tasks": club_access and not access.only_advises,
        "sections": navigation.sections(access, view_name),
        "create": navigation.quick_create(access),
        "dock": navigation.dock(access, view_name),
    }


@register.simple_tag
def kmg_shell_layout(route):
    """Choose a presentation layout without changing route authorization."""
    if route is None:
        return "reading"
    namespace, name = route.namespace, route.url_name or ""
    if namespace == "aiassist":
        if name.startswith(("research_", "studio")):
            return "research"
        return "music" if name.startswith(("music_coach", "practice_")) else "chat"
    if namespace == "social":
        if name in {"feed", "post_detail"}:
            return "feed"
        if name in {"music_hub", "playlist_detail"}:
            return "music"
        return "workspace"
    if namespace in {"events", "registrations", "feedback"}:
        return "event"
    if namespace in {"operations", "organizing", "organization", "programs", "recruitment"}:
        return "workspace"
    if namespace in {"finance", "evaluations"} or route.view_name in {
        "accounts:user_list", "accounts:audit_log", "pages:dashboard",
    }:
        return "management"
    return "reading"
