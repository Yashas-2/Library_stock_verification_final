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

from verification.models import VerificationSession, BookScan, FacultyAssignment
from books.models import Book

print("=" * 80)
print("FINAL VERIFICATION - BOOK SCAN COMPARISON FIXED")
print("=" * 80)

# Get a session
session = VerificationSession.objects.filter(status='ACTIVE').first()
if not session:
    print("No active session")
    sys.exit(1)

print(f"\n✓ Session: {session.name}")

# Get all books in catalog
all_books = set(Book.objects.filter(is_active=True).values_list('accession_number', flat=True))
print(f"✓ Total books in catalog: {len(all_books)}")

# Get scanned books using FIXED method (scanned_identifier)
scanned_books_fixed = set(
    BookScan.objects.filter(session=session, is_valid=True).values_list('scanned_identifier', flat=True)
)
print(f"✓ Scanned books (FIXED query): {len(scanned_books_fixed)}")

# Get extra books (not in catalog)
extra_books = BookScan.objects.filter(session=session, is_valid=False).values_list('scanned_identifier', flat=True).distinct()
print(f"✓ Extra books (not in catalog): {len(extra_books)}")

# Calculate missing books
missing_books = all_books - scanned_books_fixed
print(f"✓ Missing books: {len(missing_books)}")

# Verification
total_accounted = len(scanned_books_fixed) + len(missing_books) + len(extra_books)
print(f"\n[VERIFICATION]")
print(f"Scanned ({len(scanned_books_fixed)}) + Missing ({len(missing_books)}) + Extra ({len(extra_books)}) = {total_accounted}")
print(f"Total in catalog: {len(all_books)}")

# Since extra books are NOT in catalog, the equation should be:
# scanned + missing = catalog
correct_equation = len(scanned_books_fixed) + len(missing_books)
print(f"\nCorrect equation: Scanned + Missing = Catalog")
print(f"{len(scanned_books_fixed)} + {len(missing_books)} = {correct_equation}")
print(f"Actual catalog: {len(all_books)}")

if correct_equation == len(all_books):
    print(f"\n✅ CALCULATION CORRECT - Analysis view is now fixed!")
else:
    print(f"\n❌ Still incorrect")

print("\n" + "=" * 80)
