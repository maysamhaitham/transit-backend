import re

from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from finance.models import Transaction, Wallet
from finance.utils import fmt_time, transaction_to_dict
from .models import Complaint


def parse_num(pk):
    try:
        return int(str(pk).upper().replace("CMP-", ""))
    except ValueError:
        raise Http404


def row(c):
    return {
        "id": c.code,
        "from": c.user.get_full_name() or c.user.username,
        "cat": c.cat,
        "type": c.type,
        "ref": c.tx.code if c.tx else None,
        "date": fmt_time(c.created_at),
        "status": c.status,
    }


def detail(c):
    data = row(c)
    driver = c.driver
    data.update({
        "description": c.description,
        "line": c.line.name if c.line else None,
        "bus": c.bus.plate if c.bus else None,
        "driver": (driver.user.get_full_name() or driver.user.username) if driver else None,
        "decision": c.decision,
        "note": c.note,
    })
    if c.cat == Complaint.Cat.FINANCIAL:
        related = []
        if c.tx:
            qs = (
                Transaction.objects
                .filter(user=c.user, line=c.tx.line)
                .select_related("user", "line", "bus")
                .order_by("-created_at")[:10]
            )
            if c.tx and c.tx not in qs:
                qs = list(qs)
                qs.insert(0, c.tx)
            related = [transaction_to_dict(t) for t in qs]
        data["transactions"] = related
    return data


class ComplaintViewSet(viewsets.ViewSet):

    def list(self, request):
        qs = Complaint.objects.select_related("user", "tx").order_by("-created_at")

        status = request.query_params.get("status")
        if status:
            qs = qs.filter(status=status)
        cat = request.query_params.get("cat")
        if cat:
            qs = qs.filter(cat=cat)

        search = request.query_params.get("search")
        if search:
            q = (
                Q(user__first_name__icontains=search)
                | Q(user__username__icontains=search)
                | Q(type__icontains=search)
            )
            digits = re.sub(r"\D", "", search)
            if digits:
                q |= Q(id=int(digits)) | Q(tx_id=int(digits))
            qs = qs.filter(q)

        pending = Complaint.objects.filter(status=Complaint.Status.PENDING).count()
        return Response({"pendingCount": pending, "complaints": [row(c) for c in qs]})

    def retrieve(self, request, pk=None):
        qs = Complaint.objects.select_related("user", "line", "bus", "driver__user", "tx__line")
        c = get_object_or_404(qs, pk=parse_num(pk))
        return Response(detail(c))

    @action(detail=True, methods=["patch"])
    def resolve(self, request, pk=None):
        decision = request.data.get("decision")
        note = request.data.get("note", "")
        refund = bool(request.data.get("refund", False))

        if decision not in ("مقبولة", "مرفوضة"):
            return Response({"ok": False, "message": "القرار لازم يكون مقبولة أو مرفوضة"}, status=400)
        if refund and decision != "مقبولة":
            return Response({"ok": False, "message": "ما بينفع إرجاع مبلغ مع قرار الرفض"}, status=400)
        if decision == "مرفوضة" and not str(note).strip():
            return Response({"ok": False, "message": "الملاحظة إجبارية عند رفض الشكوى"}, status=400)
        num = parse_num(pk)
        with transaction.atomic():
            c = Complaint.objects.select_for_update().filter(pk=num).first()
            if c is None:
                raise Http404
            if c.status == Complaint.Status.CLOSED:
                return Response({"ok": False, "message": "الشكوى مغلقة مسبقاً"}, status=400)

            if refund:
                tx = None
                if c.tx_id:
                    tx = Transaction.objects.select_for_update().filter(pk=c.tx_id).first()
                if c.cat != Complaint.Cat.FINANCIAL or tx is None:
                    return Response({"ok": False, "message": "ما في معاملة مرتبطة للاسترجاع"}, status=400)
                if tx.status != Transaction.Status.SUCCESS:
                    return Response({"ok": False, "message": "هاي المعاملة ما بتنفع للاسترجاع"}, status=400)

                wallet, _ = Wallet.objects.select_for_update().get_or_create(user=c.user)
                wallet.balance += tx.amount
                wallet.save()
                tx.status = Transaction.Status.REFUNDED
                tx.save()

            c.decision = decision
            c.note = note
            c.status = Complaint.Status.CLOSED
            c.resolved_at = timezone.now()
            c.save()

        pending = Complaint.objects.filter(status=Complaint.Status.PENDING).count()
        return Response({"ok": True, "pendingCount": pending, "complaint": detail(c)})    