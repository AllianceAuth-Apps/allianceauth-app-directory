from django import template
from django.contrib.auth.models import User

register = template.Library()


@register.inclusion_tag("appdir/templatetags/rating_stars.html")
def rating_stars(score) -> str:
    """Renders a star field with 5 stars based on given score."""
    if score is None:
        return None
    try:
        score_normalized = max(0, min(5, float(score)))
    except ValueError:
        return None
    score_rounded = round(2 * score_normalized) / 2
    has_half_star = int(score_normalized) < score_normalized
    return {
        "score": score_normalized,
        "full_stars_range": range(int(score_rounded)),
        "has_half_star": has_half_star,
        "empty_stars_range": range(
            5 - int(score_rounded) - (1 if has_half_star else 0)
        ),
    }


@register.inclusion_tag("appdir/templatetags/user_icon.html")
def user_icon(user: User, size=None) -> str:
    """Render an icon for the given user with his/her Eve portrait."""
    try:
        return {"url": user.eve_profile.portrait_url(size)}
    except AttributeError:
        return ""


@register.simple_tag(takes_context=True)
def nav_active(context, key: str) -> str:
    """Return 'active' when key work is in current URL"""
    try:
        if key in context["request"].path:
            return "active"
    except (KeyError, AttributeError):
        pass
    return ""
