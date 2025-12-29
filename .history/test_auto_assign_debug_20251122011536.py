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
from django.test import Client
from django.contrib.auth import get_user_model

print("=" * 60)
print("AUTO-ASSIGN DEBUG TEST")
print("=" * 60)

# Check database state
staff_count = User.objects.filter(role='STAFF', is_active=True).count()
sessions = VerificationSession.objects.all()
print(f"\n✓ STAFF users (active): {staff_count}")
print(f"✓ Verification sessions: {sessions.count()}")

if sessions.exists():
    session = sessions.first()
    assigned = FacultyAssignment.objects.filter(session=session, is_active=True).count()
    print(f"✓ First session: {session.name} (ID: {session.pk})")
    print(f"✓ Already assigned in this session: {assigned}")

# Get admin user for testing
admin_user = User.objects.filter(role='ADMIN').first()
if not admin_user:
    print("\n❌ ERROR: No ADMIN user found for testing")
    sys.exit(1)

print(f"\n✓ Test user: {admin_user.username} (role: {admin_user.role})")

# Create test client
client = Client()
client.force_login(admin_user)

# Test endpoint
print(f"\n📡 Testing quick-assign endpoint...")
print(f"   Session ID: {session.pk}")
print(f"   URL: /admin/verification/verificationsession/{session.pk}/quick-assign/")
print(f"   Method: POST")
print(f"   Params: num_faculty=5")

response = client.post(
    f'/admin/verification/verificationsession/{session.pk}/quick-assign/',
    {'num_faculty': 5}
)

print(f"\n✓ Response Status: {response.status_code}")
print(f"✓ Response Content-Type: {response.get('Content-Type', 'Not set')}")

try:
    import json
    data = json.loads(response.content)
    print(f"\n✓ Response JSON:")
    for key, value in data.items():
        print(f"   {key}: {value}")
    
    if data.get('success'):
        print(f"\n✅ SUCCESS: {data.get('assigned', 0)} faculty assigned")
        # Verify assignments
        new_count = FacultyAssignment.objects.filter(session=session, is_active=True).count()
        print(f"✓ Total assignments in session now: {new_count}")
    else:
        print(f"\n❌ FAILED: {data.get('error', 'Unknown error')}")
except json.JSONDecodeError:
    print(f"\n❌ ERROR: Response is not valid JSON")
    print(f"Response: {response.content[:500]}")

print("\n" + "=" * 60)
