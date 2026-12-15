from django.urls import path

from . import views

app_name = "partners"

urlpatterns = [
    path("", views.PartnerListView.as_view(), name="partner_list"),
    path("partner/add/", views.PartnerCreateView.as_view(), name="partner_add"),
    path("partner/<int:pk>/", views.PartnerDetailView.as_view(), name="partner_detail"),
    path("partner/<int:pk>/edit/", views.PartnerUpdateView.as_view(), name="partner_edit"),
    path("partner/<int:pk>/history/", views.partner_history, name="partner_history"),
    path("export/", views.partner_export, name="partner_export"),
    path("material/", views.material_calc, name="material_calc"),
    path("users/", views.user_list, name="user_list"),
    path("log/", views.login_log, name="login_log"),
]
