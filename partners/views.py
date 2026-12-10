from django.shortcuts import render

from .models import Partner


def partner_list(request):
    partners = Partner.objects.select_related("partner_type")
    return render(request, "partners/partner_list.html", {"partners": partners})
