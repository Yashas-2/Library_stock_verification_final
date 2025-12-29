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

from verification.models import VerificationSession, BookScan
from books.models import Book

print("=" * 80)
print("FIX OLD SCANS - MARK INVALID SCANS CORRECTLY")
print("=" * 80)

# Get session
session = VerificationSession.objects.filter(status='ACTIVE').first()
print(f"\n✓ Session: {session.name}")

# Find scans with is_valid=True but book=NULL (these are the bad ones from old bulk_create)
bad_scans = BookScan.objects.filter(session=session, is_valid=True, book__isnull=True)
print(f"✓ Bad scans found (is_valid=True but book=NULL): {bad_scans.count()}")

# Fix them by checking against catalog
fixed_count = 0
for scan in bad_scans:
    try:
        book = Book.objects.get(accession_number__iexact=scan.scanned_identifier, is_active=True)
        scan.book = book
        scan.is_valid = True
        fixed_count += 1
    except Book.DoesNotExist:
        scan.is_valid = False
    except Book.MultipleObjectsReturned:
        scan.is_valid = False
    
    scan.save()

print(f"✓ Fixed: {fixed_count}")
print(f"✓ Marked as invalid: {bad_scans.count() - fixed_count}")

print("\n" + "=" * 80)
