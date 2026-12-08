from django.contrib import admin
from .models import Complaint


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "cat", "type", "status", "created_at")
    list_filter = ("status", "cat")