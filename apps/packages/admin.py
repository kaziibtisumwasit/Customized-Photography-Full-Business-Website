from django.contrib import admin
from .models import PackageCategory, Package, PackageFeature, Addon
class FeatureInline(admin.TabularInline): model=PackageFeature; extra=1
@admin.register(PackageCategory)
class CategoryAdmin(admin.ModelAdmin): list_display=('name','sort_order','active'); list_editable=('sort_order','active'); prepopulated_fields={'slug':('name',)}
@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):
    list_display=('name','category','price','photographers_required','cinematographers_required','featured','active','sort_order'); list_filter=('category','featured','active'); list_editable=('featured','active','sort_order'); search_fields=('name','description'); prepopulated_fields={'slug':('name',)}; inlines=(FeatureInline,)
@admin.register(Addon)
class AddonAdmin(admin.ModelAdmin): list_display=('name','price_label','price','sort_order','active'); list_editable=('sort_order','active')
