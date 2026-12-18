from django.utils import timezone


def fmt_time(dt):
    local = timezone.localtime(dt)
    if local.date() == timezone.localdate():
        return f"اليوم {local:%H:%M}"
    return f"{local:%Y-%m-%d %H:%M}"


def transaction_to_dict(tx):
    return {
        "id": tx.code,
        "who": tx.user.get_full_name() or tx.user.username,
        "line": tx.line.name if tx.line else (tx.line_name or None),
        "bus": tx.bus.plate if tx.bus else None,
        "amount": tx.amount,
        "time": fmt_time(tx.created_at),
        "rawDate": timezone.localtime(tx.created_at).date().isoformat(),
        "status": tx.status,
    }