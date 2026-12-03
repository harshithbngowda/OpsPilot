from django.urls import path
from core import views

urlpatterns = [
    path("", views.index, name="index"),
    path("health/", views.health, name="health"),
    path("metrics/", views.metrics, name="metrics"),
    path("api/status/", views.api_status, name="api_status"),
]
