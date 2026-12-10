from django.contrib import admin

from .models import MaterialType, Partner, PartnerProduct, PartnerType, Product, ProductType


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ("name", "partner_type", "director_last_name", "phone", "rating")
    list_filter = ("partner_type",)
    search_fields = ("name", "inn")


@admin.register(PartnerProduct)
class PartnerProductAdmin(admin.ModelAdmin):
    list_display = ("partner", "product", "quantity", "sale_date")
    list_filter = ("partner",)


admin.site.register(PartnerType)
admin.site.register(ProductType)
admin.site.register(Product)
admin.site.register(MaterialType)
