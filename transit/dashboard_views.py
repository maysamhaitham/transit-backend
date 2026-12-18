from django.db.models import Sum
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from datetime import timedelta
from complaints.models import Complaint
from finance.models import Transaction
from .models import Bus, DriverProfile, Line


@api_view(["GET"])
def overview(request):
    today_sum = Transaction.objects.filter(
        kind=Transaction.Kind.PAYMENT,
        status=Transaction.Status.SUCCESS,
        created_at__date=timezone.localdate(),
    ).aggregate(s=Sum("amount"))["s"] or 0

    return Response({
        "active_lines": Line.objects.filter(status=Line.Status.PUBLISHED).count(),
        "online_buses": Bus.objects.filter(driver__is_online=True,driver__last_update__gte=timezone.now() - timedelta(minutes=2),).count(),
        "online_drivers": DriverProfile.objects.filter(is_online=True, last_update__gte=timezone.now() - timedelta(minutes=2),).count(),
        "pending_complaints": Complaint.objects.filter(
            status=Complaint.Status.PENDING
        ).count(),
        "today_revenue": today_sum,
    })