from django.urls import path
from . import views

urlpatterns = [
    path('api/weather/', views.weather_api, name='weather_api'),
    path('api/weather/<slug:loc1>/<slug:loc2>/', views.weather_api, name='weather_api_pair'),
    path('<slug:loc1>/<slug:loc2>/', views.dashboard, name='dashboard_pair'),
    path('', views.dashboard, name='dashboard'),
]
