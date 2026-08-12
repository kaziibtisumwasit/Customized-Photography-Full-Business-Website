from django.contrib import admin
from .models import PortfolioItem, PortfolioImage, Story
class ImageInline(admin.TabularInline): model=PortfolioImage; extra=1
@admin.register(PortfolioItem)
class PortfolioAdmin(admin.ModelAdmin): list_display=('title','work_type','event_date','featured','active'); list_filter=('work_type','featured','active'); prepopulated_fields={'slug':('title',)}; inlines=(ImageInline,)
@admin.register(Story)
class StoryAdmin(admin.ModelAdmin): list_display=('title','published_at','active'); list_filter=('active',); prepopulated_fields={'slug':('title',)}
