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

from verification.models import BookScan, VerificationSession
from books.models import Book

print("=" * 80)
print("BOOK SCAN DETAILS - CHECKING BOOK FIELD POPULATION")
print("=" * 80)

# Get first active session
session = VerificationSession.objects.filter(status='ACTIVE').first()
print(f"\n✓ Session: {session.name}")

# Get all scans
scans = BookScan.objects.filter(session=session)
print(f"✓ Total scans: {scans.count()}")

print(f"\n[SCAN DETAILS]")
for scan in scans:
    book_info = "✓ Book found" if scan.book else "❌ Book NULL"
    print(f"\nScan ID: {scan.id}")
    print(f"  Scanned ID: {scan.scanned_identifier}")
    print(f"  Is Valid: {scan.is_valid}")
    print(f"  Book field: {book_info} (ID: {scan.book_id if scan.book else 'N/A'})")
    
    # Try to find the book manually
    try:
        manual_book = Book.objects.get(accession_number__iexact=scan.scanned_identifier, is_active=True)
        print(f"  Manual lookup: ✓ Found (ID: {manual_book.id})")
    except Book.DoesNotExist:
        print(f"  Manual lookup: ❌ Not found")
    except Book.MultipleObjectsReturned as e:
        print(f"  Manual lookup: ⚠️  Multiple matches found")

print("\n" + "=" * 80)
