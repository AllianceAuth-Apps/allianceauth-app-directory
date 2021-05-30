from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag()
def rating_stars(score) -> str:
    """Renders a star field with 5 stars based on given score."""
    if not score:
        return ""
    score_normalized = max(0, min(5, round(2 * score) / 2))
    full_stars_count = int(score_normalized)
    html = '<i class="fas fa-star rating-stars text-warning"></i>' * full_stars_count
    has_half_star = int(score_normalized) < score_normalized
    if has_half_star:
        html += '<i class="fas fa-star-half-alt rating-stars text-warning"></i>'
    empty_stars_count = 5 - int(score_normalized) - (1 if has_half_star else 0)
    if empty_stars_count:
        html += (
            '<i class="far fa-star rating-stars text-warning"></i>' * empty_stars_count
        )
    return format_html('<span title="{}">{}</span>', f"{score:.1f}", mark_safe(html))
