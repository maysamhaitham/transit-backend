from django.urls import path

from . import views

urlpatterns = [
    path("reports/summary", views.summary),
    path("reports/transactions", views.transactions),
    path("reports/revenue-by-line", views.revenue_by_line),
    path("reports/export", views.export),
]