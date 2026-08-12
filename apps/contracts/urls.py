from django.urls import path
from . import views
app_name='contracts'
urlpatterns=[path('<uuid:token>/',views.contract_detail,name='detail'),path('invoice/<uuid:token>/',views.invoice_detail,name='invoice_detail')]
