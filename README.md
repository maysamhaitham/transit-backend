# Masary Backend (مسارى)

Django REST API لمنظومة النقل العام (لوحة الإدارة وتطبيق السائق) — نقل حمص.

## المتطلبات

- Python 3.12 أو أحدث
- PostgreSQL، وإنشاء قاعدة بيانات اسمها transit_db

## تشغيل المشروع (Windows)

1. أنشئي ملف .env بجانب manage.py وعدّلي DB_PASSWORD (كلمة سر PostgreSQL):

copy .env.example .env
2. شغّلي:

python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python seed_homs.py --admin-password كلمة_سر_من_اختيارك
python manage.py runserver
السيرفر بيشتغل على http://127.0.0.1:8000.

## بيانات تجريبية (حمص)

أمر seed_homs.py بينشئ خطوط ومحطات وحافلات وسائقين وركاب ومعاملات وشكاوى تجريبية.
البيانات غير رسمية والإحداثيات تقريبية، وبينعمل حساب أدمن:

- اسم المستخدم: admin.homs
- كلمة السر: اللي حطيتوها بـ --admin-password

لإعادة إنشاء بيانات التجربة: python seed_homs.py --reset
(بديل عن الأدمن التجريبي: python manage.py createsuperuser).


## Endpoints لوحة الإدارة (super_admin)

| الرابط | الطريقة |
|---|---|
| /api/auth/login | POST (بدون توكن) |
| /api/auth/logout | POST |
| /api/auth/me | GET |
| /api/dashboard/overview | GET |
| /api/lines , /api/lines/:id | GET, POST, PUT, DELETE |
| /api/buses , /api/buses/:id | GET, POST, PUT, DELETE |
| /api/buses/:id/reassign | POST |
| /api/buses/dispatch-extra | POST |
| /api/buses/live-tracking | GET |
| /api/drivers | GET, POST |
| /api/drivers/:id/transfer | PATCH |
| /api/drivers/:id | DELETE |
| /api/complaints , /api/complaints/:id | GET |
| /api/complaints/:id/resolve | PATCH |
| /api/reports/summary | GET |
| /api/reports/transactions | GET |
| /api/reports/revenue-by-line | GET |
| /api/reports/export?format=xlsx | GET (ملف Excel) |


