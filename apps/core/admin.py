from django.contrib import admin
from .models import FAQ, ContactInquiry, NavigationLink, PageBlock, PaymentMethod, Service, SitePage, SiteSettings, SocialLink, Testimonial

@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    def has_add_permission(self,request): return not SiteSettings.objects.exists()

@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display=('name','method_type','account_number','client_visible','active','sort_order'); list_editable=('client_visible','active','sort_order')
@admin.register(NavigationLink)
class NavigationLinkAdmin(admin.ModelAdmin):
    list_display=('label','url','location','active','sort_order'); list_editable=('active','sort_order')
@admin.register(SocialLink)
class SocialLinkAdmin(admin.ModelAdmin):
    list_display=('name','url','active','sort_order'); list_editable=('active','sort_order')
@admin.register(PageBlock)
class PageBlockAdmin(admin.ModelAdmin):
    list_display=('page','block_type','title','theme','active','sort_order'); list_editable=('active','sort_order')

@admin.register(SitePage)
class SitePageAdmin(admin.ModelAdmin):
    list_display=('page_key','title','active','updated_at'); list_editable=('active',)
@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin): list_display=('title','active','sort_order'); list_editable=('active','sort_order'); prepopulated_fields={'slug':('title',)}
@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin): list_display=('client_name','event_name','rating','featured','active'); list_filter=('featured','active')
@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin): list_display=('question','category','sort_order','active'); list_editable=('sort_order','active')
@admin.register(ContactInquiry)
class ContactInquiryAdmin(admin.ModelAdmin): list_display=('name','email','phone','event_date','created_at','handled'); list_filter=('handled','created_at'); search_fields=('name','email','phone','message')
