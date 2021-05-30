from django import template

register = template.Library()


@register.inclusion_tag("appdir/partials/rating_stars.html")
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
