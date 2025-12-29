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

from django.test import Client
from accounts.models import User
from verification.models import VerificationSession, FacultyAssignment, BookScan
from django.contrib.auth import get_user_model
import io
import openpyxl

print("=" * 80)
print("EXCEL UPLOAD TEST CASE - FIXED VERSION")
print("=" * 80)

# Step 1: Verify database state
print("\n[STEP 1] Verifying database state...")
staff_users = User.objects.filter(role='STAFF', is_active=True)
sessions = VerificationSession.objects.filter(status='ACTIVE')
print(f"✓ STAFF users: {staff_users.count()}")
print(f"✓ Active sessions: {sessions.count()}")

# Step 2: Get a faculty WITH active assignment
print("\n[STEP 2] Finding faculty with active assignment...")
faculty = None
assignment_obj = None
for user in staff_users[:20]:
    assignment = FacultyAssignment.objects.filter(faculty=user, is_active=True).first()
    if assignment:
        faculty = user
        assignment_obj = assignment
        print(f"✓ Found: {faculty.username}")
        print(f"  - Assignment ID: {assignment_obj.id}")
        print(f"  - Assigned to session: {assignment_obj.session.name} (ID: {assignment_obj.session.id})")
        break

if not faculty or not assignment_obj:
    print("❌ No faculty with active assignment found!")
    sys.exit(1)

# Step 3: Create test Excel file
print("\n[STEP 3] Creating test Excel file...")
wb = openpyxl.Workbook()
ws = wb.active
ws['A1'] = 'accession_number'
ws['A2'] = 'TEST_ACC_001'
ws['A3'] = 'TEST_ACC_002'
ws['A4'] = 'TEST_ACC_003'

# Save to bytes
excel_bytes = io.BytesIO()
wb.save(excel_bytes)
excel_bytes.seek(0)
print(f"✓ Created Excel file with 3 test accession numbers")

# Step 4: Test the upload endpoint
print("\n[STEP 4] Testing upload endpoint...")
client = Client()
client.force_login(faculty)

# Create file-like object
from django.core.files.uploadedfile import InMemoryUploadedFile
excel_file = InMemoryUploadedFile(
    excel_bytes,
    'excel_file',
    'test.xlsx',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    excel_bytes.getbuffer().nbytes,
    None
)

print(f"✓ Logged in as: {faculty.username}")
print(f"✓ Faculty's actual session ID: {assignment_obj.session.id}")

# Send with wrong session ID (should use faculty's actual session)
response = client.post(
    '/verification/upload-excel/',
    {'excel_file': excel_file, 'session_id': 999}  # Wrong session ID
)

print(f"✓ Response status: {response.status_code}")

try:
    import json
    data = json.loads(response.content)
    print(f"✓ Response content type: JSON")
    print(f"\nResponse Details:")
    for key, value in data.items():
        if key != 'errors':
            print(f"  {key}: {value}")
    
    if data.get('errors'):
        print(f"  errors: {data.get('errors')[:3]}")
    
    if data.get('success'):
        print(f"\n✅ SUCCESS: Upload worked!")
        print(f"  - Files processed: {data.get('processed')}")
        print(f"  - Valid scans: {data.get('success_count')}")
        print(f"  - Duplicates: {data.get('duplicate_count')}")
        print(f"  - Errors: {data.get('error_count')}")
    else:
        print(f"\n❌ FAILED: {data.get('error')}")
        
except Exception as e:
    print(f"❌ Response is not valid JSON: {str(e)}")
    print(f"Response content: {response.content[:500]}")

# Step 5: Verify scans were created
print("\n[STEP 5] Verifying scans in database...")
scans = BookScan.objects.filter(session=assignment_obj.session, faculty=faculty)
print(f"✓ Total scans by {faculty.username} in their assigned session: {scans.count()}")
if scans.exists():
    print(f"  Recent scans:")
    for scan in scans.order_by('-scan_timestamp')[:5]:
        print(f"    - {scan.scanned_identifier}: {'VALID' if scan.is_valid else 'INVALID'}")

print("\n" + "=" * 80)
print("Test completed!")
