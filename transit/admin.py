from django.contrib import admin
from .models import Line, Stop, Bus, DriverProfile


class StopInline(admin.TabularInline):
    model = Stop
    extra = 1


@admin.register(Line)
class LineAdmin(admin.ModelAdmin):
    inlines = [StopInline]
    list_display = ("name", "fare", "status")
admin.site.register(Bus)
admin.site.register(DriverProfile)    