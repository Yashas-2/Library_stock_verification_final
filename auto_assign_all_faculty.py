#!/usr/bin/env python
import os
import sys
import django

# Setup Django
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DJANGO_PROJECT_DIR = os.path.join(PROJECT_ROOT, 'library_system')
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(DJANGO_PROJECT_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'library_system.settings')
django.setup()

from accounts.models import User
from verification.models import VerificationSession, FacultyAssignment
from notifications.models import Notification

print("=" * 70)
print("AUTO-ASSIGNING UNASSIGNED FACULTY")
print("=" * 70)

# Get first active session
session = VerificationSession.objects.filter(status='ACTIVE').first()
if not session:
    print("❌ No active session found!")
    sys.exit(1)

print(f"\n✓ Selected session: {session.name} (ID: {session.pk})")

# Get all unassigned STAFF users
staff_users = User.objects.filter(role='STAFF', is_active=True)
assigned_ids = FacultyAssignment.objects.filter(is_active=True).values_list('faculty_id', flat=True)
unassigned = staff_users.exclude(id__in=assigned_ids)

print(f"✓ Unassigned faculty count: {unassigned.count()}")

# Auto-assign all unassigned faculty
assigned_count = 0
for faculty in unassigned:
    try:
        assignment = FacultyAssignment.objects.create(
            session=session,
            faculty=faculty,
            assigned_by=User.objects.filter(role='ADMIN').first()  # Use admin user
        )
        
        # Create notification
        try:
            Notification.objects.create(
                recipient=faculty,
                message=f'You have been auto-assigned to verification session: {session.name}',
                link='/verification/scanner/'
            )
        except:
            pass
        
        assigned_count += 1
        print(f"  ✓ {faculty.username} → {session.name}")
        
    except Exception as e:
        print(f"  ❌ {faculty.username}: {str(e)}")

print(f"\n✓ Total assigned: {assigned_count}")
print(f"✓ All {assigned_count} faculty can now access the scanner!")

print("\n" + "=" * 70)
