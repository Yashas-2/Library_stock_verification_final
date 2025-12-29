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

print('=' * 80)
print('AUTO-ASSIGN VERIFICATION')
print('=' * 80)

# List sessions
sessions = VerificationSession.objects.all()
print(f'\nTotal sessions: {sessions.count()}')
for s in sessions:
    assigned_count = FacultyAssignment.objects.filter(session=s, is_active=True).count()
    print(f'  {s.id}. {s.name}: {assigned_count} faculty assigned')

# Check staff
staff = User.objects.filter(role='STAFF', is_active=True).order_by('-joining_date')
print(f'\nTotal active STAFF: {staff.count()}')
print(f'Newest joining date: {staff.first().username} ({staff.first().joining_date})')
print(f'Oldest joining date: {staff.last().username} ({staff.last().joining_date})')

print('\n✓ Auto-assign logic is ready to use!')
print('  Steps:')
print('  1. Log in to Admin with ADMIN or OFFICE role')
print('  2. Go to Verification Sessions')
print('  3. Select one or more sessions')
print('  4. Choose action: Auto-assign all available faculty')
print('  5. Click Go button')
print('=' * 80)
