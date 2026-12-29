"""Permission-aware navigation for the authenticated shell."""

from django import template

from aiassist.music_coach.views import enabled as music_coach_enabled
from aiassist.views import _has_studio_access, music_research_enabled
from organization.permissions import PermissionEngine

register = template.Library()


@register.simple_tag(takes_context=True)
def kmg_navigation(context, user, club_access):
    if user.is_locked:
        return {}
    nav = {"music_coach": music_coach_enabled(), "legacy_access": True}
    if not club_access:
        return nav

    preloaded = context.get("actor_permission_inputs")
    if preloaded is None:
        preloaded = PermissionEngine.preload_actor_permissions(user)
    access = PermissionEngine.summarize_actor_context(user, _preloaded=preloaded)
    studio = context.get("can_open_studio")
    if studio is None:
        studio = _has_studio_access(user, _preloaded=preloaded)
    governance = access["can_access_club_governance"]
    return {
        **nav,
        "studio": studio,
        "research": studio and music_research_enabled(),
        "governance": governance,
        "tasks": not (access["is_advisor"] and not access["departments"] and not governance),
        "advisor": PermissionEngine.authorize(user, "club.overview.supervise", _preloaded=preloaded),
        "internal_events": PermissionEngine.authorize(user, "club.event.view_internal", _preloaded=preloaded),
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
