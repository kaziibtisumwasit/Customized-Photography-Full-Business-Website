from django.urls import path
from . import views
app_name='portfolio'
urlpatterns=[
    path('portfolio/',views.portfolio_list,name='list'),
    path('portfolio/<slug:slug>/',views.portfolio_detail,name='detail'),
    path('films/',views.film_list,name='films'),
    path('stories/',views.story_list,name='stories'),
    path('stories/<slug:slug>/',views.story_detail,name='story_detail'),
]
