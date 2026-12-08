from django.urls import path

from . import views

urlpatterns = [
    path("reports/summary", views.summary),
    path("reports/transactions", views.transactions),
]