from django import template
from django.db.models import Sum

from partners.models import Partner, PartnerProduct

register = template.Library()


@register.simple_tag
def partners_count():
    return Partner.objects.count()


@register.simple_tag
def total_sold():
    return PartnerProduct.objects.aggregate(total=Sum("quantity"))["total"] or 0


@register.inclusion_tag("partners/tags/top_partners.html")
def top_partners(count=3):
    """Боковая панель: партнеры, которые продали больше всего продукции."""
    partners = (
        Partner.objects.select_related("partner_type")
        .annotate(total=Sum("sales__quantity"))
        .filter(total__isnull=False)
        .order_by("-total")[:count]
    )
    return {"partners": partners}


@register.filter
def phone(value):
    """493 123 45 67 -> +7 (493) 123-45-67"""
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    if len(digits) == 11 and digits[0] in "78":
        digits = digits[1:]
    if len(digits) != 10:
        return value
    return f"+7 ({digits[:3]}) {digits[3:6]}-{digits[6:8]}-{digits[8:]}"


@register.filter
def thousands(value):
    """12500 -> 12 500"""
    try:
        return f"{int(value):,}".replace(",", " ")
    except (ValueError, TypeError):
        return value
