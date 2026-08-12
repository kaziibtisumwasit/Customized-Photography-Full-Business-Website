from django.urls import path
from . import views
app_name='core'
urlpatterns=[
 path('',views.home,name='home'),path('about/',views.about,name='about'),
 path('services/',views.services,name='services'),path('services/<slug:slug>/',views.service_detail,name='service_detail'),
 path('faq/',views.faq,name='faq'),path('contact/',views.contact,name='contact'),
 path('privacy/',views.privacy,name='privacy'),path('terms/',views.terms,name='terms'),
 path('health/',views.health,name='health'),path('robots.txt',views.robots_txt,name='robots'),
]
