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

print("=" * 70)
print("FACULTY ASSIGNMENT STATUS CHECK")
print("=" * 70)

# Get all STAFF users
staff_users = User.objects.filter(role='STAFF', is_active=True)
print(f"\n✓ Total STAFF users (active): {staff_users.count()}")

# Get all sessions
sessions = VerificationSession.objects.all()
print(f"✓ Total verification sessions: {sessions.count()}")
for session in sessions:
    print(f"  - {session.name} (ID: {session.pk}, Status: {session.status})")

# Check assignments
print(f"\n✓ Total faculty assignments: {FacultyAssignment.objects.count()}")
active_assignments = FacultyAssignment.objects.filter(is_active=True)
print(f"✓ Active assignments: {active_assignments.count()}")

# Show faculty WITHOUT assignments
unassigned_faculty = []
for user in staff_users[:10]:  # Show first 10
    has_assignment = FacultyAssignment.objects.filter(
        faculty=user, 
        is_active=True
    ).exists()
    status = "✓ Has assignment" if has_assignment else "❌ NO ASSIGNMENT"
    print(f"  {user.username}: {status}")
    if not has_assignment:
        unassigned_faculty.append(user)

print(f"\n⚠️  Faculty without active assignments: {len([u for u in staff_users if not FacultyAssignment.objects.filter(faculty=u, is_active=True).exists()])}")

# Check if we can auto-assign
if sessions.exists() and unassigned_faculty:
    print(f"\n💡 Suggestion: Auto-assign {len(unassigned_faculty)} unassigned faculty to a session")
    print(f"   This would allow them to access the scanner")

print("\n" + "=" * 70)
