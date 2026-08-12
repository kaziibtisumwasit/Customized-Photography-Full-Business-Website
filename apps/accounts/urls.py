from django.urls import path
from . import views
app_name='accounts'
urlpatterns=[
 path('login/',views.ClientLoginView.as_view(),name='login'),
 path('logout/',views.ClientLogoutView.as_view(),name='logout'),
 path('register/',views.register,name='register'),
 path('dashboard/',views.dashboard,name='dashboard'),
]
