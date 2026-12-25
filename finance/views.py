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
from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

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
    commissions = 0
    net_revenue = ok_sum - refunded_sum - commissions
    

    return Response({
        "net_revenue": net_revenue,
        "commissions": commissions,
        "trips_count": ok.count(),
        "total": ok_sum,
    })


@api_view(["GET"])
def transactions(request):
    qs = Transaction.objects.select_related("user", "line", "bus").order_by("-created_at")
    kind = request.query_params.get("kind")
    if kind:
        qs = qs.filter(kind=kind)
    else:
        qs = qs.exclude(kind=Transaction.Kind.TOPUP)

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
@api_view(["GET"])
def revenue_by_line(request):
    start, end = get_range(request, required=True)
    rows = (
        Transaction.objects.filter(
            kind=Transaction.Kind.PAYMENT,
            status=Transaction.Status.SUCCESS,
            created_at__date__range=(start, end),
            line__isnull=False,
        )
        .values("line_id", "line__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    grand = sum(r["total"] for r in rows)
    data = [
        {
            "line_id": r["line_id"],
            "line": r["line__name"],
            "revenue": r["total"],
            "percent": round(r["total"] * 100 / grand, 1) if grand else 0,
        }
        for r in rows
    ]
    return Response(data)
@api_view(["GET"])
def export(request):
    if request.query_params.get("format", "xlsx") != "xlsx":
        return Response({"message": "الصيغة المدعومة: xlsx"}, status=400)

    rng = get_range(request, required=True)
    qs = (
        Transaction.objects.select_related("user", "line", "bus")
        .exclude(kind=Transaction.Kind.TOPUP)
        .filter(created_at__date__range=rng)
        .order_by("-created_at")
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "Transactions"
    ws.sheet_view.rightToLeft = True

    headers = ["رقم المعاملة", "الراكب", "الخط", "الحافلة", "المبلغ", "التاريخ", "الوقت", "الحالة"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0F1B33")

    for t in qs:
        local = timezone.localtime(t.created_at)
        ws.append([
            t.code,
            t.user.get_full_name() or t.user.username,
            t.line.name if t.line else "",
            t.bus.plate if t.bus else "",
            t.amount,
            local.date().isoformat(),
            local.strftime("%H:%M"),
            t.status,
        ])

    for col, width in zip("ABCDEFGH", (14, 20, 24, 14, 12, 14, 10, 12)):
        ws.column_dimensions[col].width = width

    buf = BytesIO()
    wb.save(buf)
    response = HttpResponse(
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="transactions.xlsx"'
    return response