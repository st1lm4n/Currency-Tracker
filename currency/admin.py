from django.contrib import admin
from .models import CurrencyRate, RequestLog


@admin.register(CurrencyRate)
class CurrencyRateAdmin(admin.ModelAdmin):
    list_display = ("rate", "timestamp", "source")
    list_filter = ("timestamp", "source")
    search_fields = ("rate", "source")
    readonly_fields = ("timestamp",)
    date_hierarchy = "timestamp"


@admin.register(RequestLog)
class RequestLogAdmin(admin.ModelAdmin):
    list_display = (
        "endpoint",
        "status_code",
        "response_time",
        "timestamp",
        "ip_address",
    )
    list_filter = ("status_code", "timestamp", "endpoint")
    search_fields = ("endpoint", "ip_address", "user_agent")
    readonly_fields = ("timestamp",)
    date_hierarchy = "timestamp"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
