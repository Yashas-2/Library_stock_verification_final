import os
import sys
import django
from pathlib import Path

# Setup Django
PROJECT_ROOT = Path(__file__).resolve().parent
DJANGO_PROJECT_DIR = PROJECT_ROOT / 'library_system'
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(DJANGO_PROJECT_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'library_system.settings')
django.setup()

from verification.models import VerificationSession, FacultyAssignment
from accounts.models import User

session = VerificationSession.objects.first()
print(f'Testing auto-assign for session: {session.name} (ID: {session.id})\n')

# Get all STAFF faculty ordered by joining_date DESC
all_staff = User.objects.filter(role='STAFF', is_active=True).order_by('-joining_date')
print(f'Total STAFF (ordered by newest joining_date): {all_staff.count()}')
for u in all_staff[:5]:
    print(f'  - {u.username}: {u.joining_date}')

# Get already assigned
already_assigned_ids = FacultyAssignment.objects.filter(
    session=session, is_active=True
).values_list('faculty_id', flat=True)
print(f'\nAlready assigned: {len(already_assigned_ids)}')

# Available faculty
available = all_staff.exclude(id__in=already_assigned_ids)
print(f'Available to assign: {available.count()}')

# Create assignments
admin_user = User.objects.filter(role='ADMIN').first()
count = 0
for faculty in available[:5]:
    assignment, created = FacultyAssignment.objects.get_or_create(
        session=session,
        faculty=faculty,
        defaults={'assigned_by': admin_user}
    )
    if created:
        print(f'✓ Assigned: {faculty.username}')
        count += 1

print(f'\nTotal assigned in test: {count}')
print(f'\nFinal assignments count for session: {FacultyAssignment.objects.filter(session=session, is_active=True).count()}')
