# -*- coding: utf-8 -*-
"""
بيانات تجريبية لمنظومة النقل العام في حمص (مسارى).

تنبيه: الخطوط والمحطات والإحداثيات والأسماء والأرقام هنا بيانات *تجريبية*
مبنية على أسماء أحياء حقيقية بحمص، والإحداثيات تقريبية. ما هي بيانات رسمية.
بيانات المديرية الحقيقية لازم تنحط بدلها لاحقاً.

التشغيل (من مجلد المشروع، بجانب manage.py):
    python seed_homs.py                      # إنشاء البيانات
    python seed_homs.py --reset              # حذف بيانات التجربة وإعادة إنشائها
    python seed_homs.py --admin-password X   # تحديد كلمة سر الأدمن
    python seed_homs.py --demo-password X    # كلمة سر موحدة للسائقين والركاب (للتجربة فقط)

الحساب: admin.homs (الاسم الظاهر: مديرية النقل · حمص). إذا ما حددتي كلمة سر
بينعمل له كلمة عشوائية وبتنطبع مرة وحدة بآخر التشغيل.
"""
import argparse
import os
import random
import secrets
import sys
from datetime import timedelta

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.db import transaction  # noqa: E402
from django.utils import timezone  # noqa: E402

from complaints.models import Complaint  # noqa: E402
from finance.models import Transaction, Wallet  # noqa: E402
from transit.models import Bus, DriverProfile, Line, Stop  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

User = get_user_model()

# ---------------------------------------------------------------- المعطيات
# (خط العرض، خط الطول) تقريبية
PLACES = {
    "ساحة الساعة": (34.7312, 36.7134),
    "الحميدية": (34.7345, 36.7158),
    "باب السباع": (34.7395, 36.7196),
    "باب الدريب": (34.7283, 36.7108),
    "جورة الشياح": (34.7336, 36.7198),
    "الخالدية": (34.7352, 36.7050),
    "عكرمة": (34.7385, 36.7085),
    "الأرمن": (34.7330, 36.7072),
    "الوعر": (34.7435, 36.6905),
    "كرم اللوز": (34.7298, 36.7228),
    "الزهراء": (34.7385, 36.7305),
    "الغوطة": (34.7248, 36.7185),
    "الإنشاءات": (34.7215, 36.7140),
    "بابا عمرو": (34.7215, 36.7005),
    "الكراجات": (34.7268, 36.7220),
    "الحضارة": (34.7185, 36.7085),
    "جامعة البعث": (34.7095, 36.7040),
}

# (اسم الخط، الأجرة، الحالة، المحطات بالترتيب، عدد الحافلات)
LINES = [
    ("الكراجات – الجامعة", 2500, "منشور",
     ["الكراجات", "كرم اللوز", "ساحة الساعة", "باب الدريب", "الإنشاءات", "الحضارة", "جامعة البعث"], 5),
    ("الوعر – ساحة الساعة", 2000, "منشور",
     ["الوعر", "عكرمة", "الأرمن", "الخالدية", "الحميدية", "ساحة الساعة"], 4),
    ("الزهراء – ساحة الساعة", 2000, "منشور",
     ["الزهراء", "باب السباع", "جورة الشياح", "الحميدية", "ساحة الساعة"], 4),
    ("كرم اللوز – الجامعة", 2500, "منشور",
     ["كرم اللوز", "الغوطة", "الإنشاءات", "الحضارة", "جامعة البعث"], 4),
    ("عكرمة – الزهراء", 2500, "منشور",
     ["عكرمة", "الخالدية", "ساحة الساعة", "جورة الشياح", "باب السباع", "الزهراء"], 3),
    ("بابا عمرو – الكراجات", 2000, "منشور",
     ["بابا عمرو", "الإنشاءات", "باب الدريب", "ساحة الساعة", "الكراجات"], 3),
    ("الغوطة – الوعر", 3000, "منشور",
     ["الغوطة", "كرم اللوز", "ساحة الساعة", "الخالدية", "الوعر"], 3),
    ("باب السباع – جامعة البعث", 3000, "مسودة",
     ["باب السباع", "ساحة الساعة", "الإنشاءات", "الحضارة", "جامعة البعث"], 0),
]

MALE = ["أحمد", "محمد", "خالد", "يوسف", "عمر", "سامر", "ماهر", "رامي", "فادي", "باسل",
        "حسام", "نادر", "وسيم", "جمال", "طارق", "هيثم", "زياد", "علاء", "مازن", "بشار"]
FEMALE = ["رنا", "ليلى", "سلمى", "هالة", "ريم", "دانيا", "لينا", "نور", "هبة", "سوسن"]
FAMILY = ["الحسن", "العلي", "الخطيب", "الديب", "المصري", "حداد", "سليمان", "درويش",
          "قصاب", "الأحمد", "شاهين", "ناصر", "إبراهيم", "الحموي", "العمر", "كحيل",
          "صالح", "منصور"]

_plate_rng = random.Random(7)
PLATES = [str(n) for n in _plate_rng.sample(range(100000, 999999), 40)]

FIN_TYPES = {
    "خصم مكرر": "انخصم مني مبلغ الرحلة مرتين",
    "خصم بدون ركوب": "انخصم مبلغ ولم أستخدم الحافلة",
}
GENERAL_TYPES = {
    "سلوك السائق": "تعامل غير لائق من السائق",
    "سرعة زائدة": "السائق يقود بسرعة زائدة",
    "ازدحام": "الحافلة ممتلئة بشكل كبير",
    "عدم الالتزام بالمسار": "الحافلة غيّرت المسار المعتاد",
    "تأخير": "تأخرت الحافلة عن موعدها",
}


# ---------------------------------------------------------------- مساعدات
def parse_args():
    p = argparse.ArgumentParser(description="بيانات تجريبية لنقل حمص")
    p.add_argument("--reset", action="store_true", help="حذف بيانات التجربة وإعادة إنشائها")
    p.add_argument("--admin-password", default=None)
    p.add_argument("--demo-password", default=None)
    return p.parse_args()


def seeded():
    return Line.objects.filter(name=LINES[0][0]).exists()


def reset():
    User.objects.filter(username__startswith="driver.h").delete()
    User.objects.filter(username__startswith="rider.h").delete()
    Bus.objects.filter(plate__in=PLATES).delete()
    Line.objects.filter(name__in=[l[0] for l in LINES]).delete()
    print("تم حذف بيانات التجربة القديمة")


def new_user(username, full_name, role, phone, password):
    u = User(username=username, first_name=full_name, role=role, phone=phone)
    if password:
        u.set_password(password)
    else:
        u.set_unusable_password()
    u.save()
    return u


def ensure_admin(password_arg):
    admin = User.objects.filter(username="admin.homs").first()
    generated = None
    if admin is None:
        password = password_arg or secrets.token_urlsafe(9)
        if not password_arg:
            generated = password
        User.objects.create_superuser(
            username="admin.homs", email="", password=password,
            first_name="مديرية النقل · حمص",
        )
    elif password_arg:
        admin.set_password(password_arg)
        admin.save()
    return generated


def local_ts(rng, days_back):
    now = timezone.localtime()
    ts = (now - timedelta(days=days_back)).replace(
        hour=rng.randint(6, 21), minute=rng.randint(0, 59), second=0, microsecond=0
    )
    if ts > now:
        ts = now - timedelta(minutes=rng.randint(5, 120))
    return ts


# ---------------------------------------------------------------- الإنشاء
def seed(args):
    rng = random.Random(2026)
    now = timezone.now()
    today = timezone.localdate()

    generated_password = ensure_admin(args.admin_password)

    # --- الخطوط والمحطات
    lines = []
    for name, fare, status, stop_names, bus_count in LINES:
        path = [[PLACES[s][0], PLACES[s][1]] for s in stop_names]
        line = Line.objects.create(name=name, fare=fare, status=status, path=path)
        for order, s in enumerate(stop_names, start=1):
            Stop.objects.create(line=line, name=s, lat=PLACES[s][0], lng=PLACES[s][1], order=order)
        lines.append((line, bus_count))

    # --- الحافلات
    plates = iter(PLATES)

    def make_bus(line, status):
        return Bus.objects.create(
            plate=next(plates), seats=rng.choice([30, 35, 40, 45, 50]),
            line=line, status=status,
        )

    active_buses = []
    for line, count in lines:
        for _ in range(count):
            active_buses.append(make_bus(line, Bus.Status.ONLINE))
    for _ in range(4):
        make_bus(None, Bus.Status.SPARE)
    for _ in range(2):
        make_bus(None, Bus.Status.BROKEN)

    # --- السائقون
    drivers = []
    for i in range(1, len(active_buses) + 3):
        bus = active_buses[i - 1] if i <= len(active_buses) else None
        user = new_user(
            f"driver.h{i}", f"{rng.choice(MALE)} {rng.choice(FAMILY)}",
            User.Role.DRIVER, f"0900000{i:03d}", args.demo_password,
        )
        online = bus is not None and rng.random() < 0.8
        fields = dict(
            user=user, bus=bus, is_online=online,
            license_number=str(rng.randint(100000, 999999)),
            license_expiry=today + timedelta(days=rng.randint(120, 1500)),
        )
        if online:
            stops = list(bus.line.stops.all())
            s = rng.choice(stops)
            fields.update(
                lat=s.lat + rng.uniform(-0.0015, 0.0015),
                lng=s.lng + rng.uniform(-0.0015, 0.0015),
                speed=rng.randint(15, 45), heading=rng.randint(0, 359),
                last_update=now - timedelta(seconds=rng.randint(5, 40)),
            )
        drivers.append(DriverProfile.objects.create(**fields))

    # --- الركاب والمحافظ
    riders = []
    for i in range(1, 41):
        user = new_user(
            f"rider.h{i}", f"{rng.choice(MALE + FEMALE)} {rng.choice(FAMILY)}",
            User.Role.PASSENGER, f"0910000{i:03d}", args.demo_password,
        )
        Wallet.objects.create(user=user, balance=rng.randrange(0, 50001, 500))
        riders.append(user)

    # --- المعاملات (آخر 7 أيام)
    published = [l for l, c in lines if c > 0]
    buses_by_line = {}
    for b in active_buses:
        buses_by_line.setdefault(b.line_id, []).append(b)

    payments = []
    for _ in range(140):
        line = rng.choice(published)
        bus = rng.choice(buses_by_line[line.id])
        status = rng.choices(
            [Transaction.Status.SUCCESS, Transaction.Status.PENDING,
             Transaction.Status.REJECTED, Transaction.Status.REFUNDED],
            weights=[88, 4, 4, 4],
        )[0]
        payments.append(Transaction.objects.create(
            user=rng.choice(riders), kind=Transaction.Kind.PAYMENT, amount=line.fare,
            status=status, line=line, bus=bus, created_at=local_ts(rng, rng.randint(0, 6)),
        ))
    for _ in range(25):
        Transaction.objects.create(
            user=rng.choice(riders), kind=Transaction.Kind.TOPUP,
            amount=rng.choice([5000, 10000, 20000]), status=Transaction.Status.SUCCESS,
            created_at=local_ts(rng, rng.randint(0, 6)),
        )

    # --- الشكاوى
    driver_by_bus = {d.bus_id: d for d in drivers if d.bus_id}
    ok_payments = [t for t in payments if t.status == Transaction.Status.SUCCESS]
    rng.shuffle(ok_payments)

    plan = [  # (مالية؟، مغلقة؟، القرار)
        (True, False, ""), (True, False, ""), (False, False, ""),
        (True, True, "مقبولة"), (True, True, "مقبولة"), (True, True, "مرفوضة"),
        (False, True, "مقبولة"), (False, True, "مقبولة"),
    ]
    for financial, closed, decision in plan:
        created = local_ts(rng, rng.randint(0, 4))
        data = dict(created_at=created)
        if financial:
            tx = ok_payments.pop()
            ctype = rng.choice(list(FIN_TYPES))
            data.update(user=tx.user, cat=Complaint.Cat.FINANCIAL, type=ctype,
                        description=FIN_TYPES[ctype], line=tx.line, bus=tx.bus,
                        driver=driver_by_bus.get(tx.bus_id), tx=tx)
        else:
            bus = rng.choice(active_buses)
            ctype = rng.choice(list(GENERAL_TYPES))
            data.update(user=rng.choice(riders), cat=Complaint.Cat.GENERAL, type=ctype,
                        description=GENERAL_TYPES[ctype], line=bus.line, bus=bus,
                        driver=driver_by_bus.get(bus.id))
        if closed:
            data.update(
                status=Complaint.Status.CLOSED, decision=decision,
                note="تم رد المبلغ لمحفظتك" if (financial and decision == "مقبولة")
                else ("تمت المراجعة واتخاذ الإجراء المناسب" if decision == "مقبولة"
                      else "لم يثبت وجود خطأ"),
                resolved_at=created + timedelta(hours=rng.randint(1, 20)),
            )
            if financial and decision == "مقبولة":
                tx.status = Transaction.Status.REFUNDED
                tx.save()
        Complaint.objects.create(**data)

    return generated_password


def main():
    args = parse_args()
    if args.reset:
        reset()
    elif seeded():
        print("بيانات حمص موجودة أصلاً. استخدمي --reset لإعادة إنشائها.")
        return

    with transaction.atomic():
        generated = seed(args)

    print("\nتم إنشاء بيانات حمص التجريبية ✅")
    print(f"  الخطوط: {Line.objects.count()}  المحطات: {Stop.objects.count()}  الحافلات: {Bus.objects.count()}")
    print(f"  السائقون: {DriverProfile.objects.count()}  الركاب: {User.objects.filter(role='passenger').count()}")
    print(f"  المعاملات: {Transaction.objects.count()}  الشكاوى: {Complaint.objects.count()}")
    print("\nحساب الأدمن: admin.homs")
    if generated:
        print(f"كلمة السر (انسخيها هلأ، ما رح تنعرض مرة تانية): {generated}")
    elif args.admin_password:
        print("كلمة السر: اللي حددتيها بـ --admin-password")
    else:
        print("كلمة السر: نفس اللي انعملت أول مرة")


if __name__ == "__main__":
    main()
