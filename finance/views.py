from django.shortcuts import render

# Create your views here.
import re
from datetime import timedelta

from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Transaction
from .utils import transaction_to_dict


def get_range(request, required):
    period = request.query_params.get("period")
    if not period:
        if required:
            period = "daily"
        else:
            return None
    today = timezone.localdate()
    if period == "custom":
        start = parse_date(request.query_params.get("start_date") or "")
        end = parse_date(request.query_params.get("end_date") or "")
        if start is None or end is None:
            raise ValidationError({"message": "حددي start_date و end_date بصيغة YYYY-MM-DD"})
        return start, end
    days = {"daily": 0, "weekly": 6, "monthly": 29}.get(period, 0)
    return today - timedelta(days=days), today


@api_view(["GET"])
def summary(request):
    start, end = get_range(request, required=True)
    qs = Transaction.objects.filter(
        kind=Transaction.Kind.PAYMENT,
        created_at__date__range=(start, end),
    )
    ok = qs.filter(status=Transaction.Status.SUCCESS)
    refunded = qs.filter(status=Transaction.Status.REFUNDED)

    ok_sum = ok.aggregate(s=Sum("amount"))["s"] or 0
    refunded_sum = refunded.aggregate(s=Sum("amount"))["s"] or 0
    total = ok_sum + refunded_sum
    commissions = 0

    return Response({
        "net_revenue": total - refunded_sum - commissions,
        "commissions": commissions,
        "trips_count": ok.count(),
        "total": total,
    })


@api_view(["GET"])
def transactions(request):
    qs = Transaction.objects.select_related("user", "line", "bus").order_by("-created_at")

    rng = get_range(request, required=False)
    if rng:
        qs = qs.filter(created_at__date__range=rng)

    line_id = request.query_params.get("line_id")
    if line_id:
        qs = qs.filter(line_id=line_id)
    bus_id = request.query_params.get("bus_id")
    if bus_id:
        qs = qs.filter(bus_id=bus_id)
    status = request.query_params.get("status")
    if status:
        qs = qs.filter(status=status)

    search = request.query_params.get("search")
    if search:
        q = Q(user__first_name__icontains=search) | Q(user__username__icontains=search)
        digits = re.sub(r"\D", "", search)
        if digits:
            q |= Q(id=int(digits))
        qs = qs.filter(q)

    return Response([transaction_to_dict(t) for t in qs])