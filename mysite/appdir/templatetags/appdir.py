from django import template

register = template.Library()


@register.filter(name="star_counts")
def star_counts(score: float) -> dict:
    if not score:
        return None
    score_normalized = round(2 * score) / 2
    has_half_star = int(score_normalized) < score_normalized
    return {
        "full_stars": int(score_normalized),
        "has_half_star": has_half_star,
        "empty_stars": 5 - int(score_normalized) - (1 if has_half_star else 0),
    }
