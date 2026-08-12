from django.urls import path
from . import views
app_name='bookings'
urlpatterns=[
 path('availability/<slug:slug>/',views.check_availability,name='availability'),
 path('start/<slug:slug>/',views.start_booking,name='start'),
 path('<uuid:token>/payment/',views.payment,name='payment'),
 path('<uuid:token>/submitted/',views.submitted,name='submitted'),
 path('<uuid:token>/status/',views.status,name='status'),
]
