import os
import sys
import django
from pathlib import Path

# Ensure project root is in path
sys.path.insert(0, str(PROJECT_ROOT))
PROJECT_ROOT = Path(__file__).resolve().parents[1]
# Django project directory (contains manage.py)
DJANGO_PROJECT_DIR = PROJECT_ROOT / 'library_system'
# Ensure Django project dir is on path so imports like 'library_system.settings' resolve
sys.path.insert(0, str(DJANGO_PROJECT_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'library_system.settings')
django.setup()

from accounts.models import User
import datetime

try:
    import openpyxl
except Exception as e:
    print('openpyxl not installed:', e)
    raise

SAMPLE_PATH = PROJECT_ROOT / 'tmp'
SAMPLE_PATH.mkdir(exist_ok=True)
SAMPLE_FILE = SAMPLE_PATH / 'sample_faculty.xlsx'

# Create sample excel
wb = openpyxl.Workbook()
ws = wb.active
ws.title = 'Faculty'
headers = ['employee_id', 'first_name', 'last_name', 'email', 'department', 'phone', 'joining_date']
ws.append(headers)
ws.append(['FAC001', 'Alice', 'Anderson', 'alice.anderson@example.com', 'Math', '1234567890', datetime.date(2020,5,1)])
ws.append(['FAC002', 'Bob', 'Brown', 'bob.brown@example.com', 'Physics', '0987654321', datetime.date(2021,8,15)])
wb.save(SAMPLE_FILE)
print('Sample Excel created at', SAMPLE_FILE)

# Import logic (similar to admin import)
wb = openpyxl.load_workbook(SAMPLE_FILE)
ws = wb.active
rows = list(ws.iter_rows(values_only=True))
header = [str(h).strip() if h is not None else '' for h in rows[0]]
created = 0
updated = 0
errors = []

for row_idx, row in enumerate(rows[1:], start=2):
    try:
        data = {header[i].lower(): row[i] for i in range(len(header)) if header[i]}

        employee_id = data.get('employee_id') or data.get('id')
        first_name = data.get('first_name') or data.get('firstname') or ''
        last_name = data.get('last_name') or data.get('lastname') or ''
        email = data.get('email')
        department = data.get('department') or ''
        phone = data.get('phone') or ''
        joining_date = data.get('joining_date') or data.get('date')

        if joining_date and isinstance(joining_date, datetime.datetime):
            joining_date = joining_date.date()

        username = None
        if email:
            username = str(email).split('@')[0]
        elif employee_id:
            username = str(employee_id)
        else:
            username = (str(first_name) + str(last_name)).strip() or None

        if not username:
            raise ValueError('Missing username/email/employee_id')

        user_qs = None
        if email:
            user_qs = User.objects.filter(email__iexact=email)
        if not user_qs or not user_qs.exists():
            if employee_id:
                user_qs = User.objects.filter(employee_id=str(employee_id))

        if user_qs and user_qs.exists():
            user = user_qs.first()
            user.first_name = first_name or user.first_name
            user.last_name = last_name or user.last_name
            user.email = email or user.email
            user.department = department or user.department
            user.phone = phone or user.phone
            if joining_date:
                user.joining_date = joining_date
            user.role = 'STAFF'
            if employee_id:
                user.employee_id = str(employee_id)
            user.save()
            updated += 1
        else:
            username_base = username
            counter = 0
            while User.objects.filter(username=username).exists():
                counter += 1
                username = f"{username_base}{counter}"

            user = User.objects.create(username=username,
                                       first_name=first_name or '',
                                       last_name=last_name or '',
                                       email=email or '',
                                       department=department or '',
                                       phone=phone or '',
                                       role='STAFF')
            if employee_id:
                user.employee_id = str(employee_id)
            if joining_date:
                user.joining_date = joining_date
            user.set_unusable_password()
            user.save()
            created += 1
    except Exception as ex:
        errors.append(f'Row {row_idx}: {ex}')

print('Import Summary:')
print('Created:', created)
print('Updated:', updated)
if errors:
    print('Errors (first 10):')
    for e in errors[:10]:
        print(' -', e)
else:
    print('No errors')
