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
print("BOOK SCAN COMPARISON ANALYSIS")
print("=" * 80)

# Get first active session
session = VerificationSession.objects.filter(status='ACTIVE').first()
if not session:
    print("❌ No active session found!")
    sys.exit(1)

print(f"\n✓ Session: {session.name} (ID: {session.pk})")

# Get all books in catalog
all_books = set(Book.objects.filter(is_active=True).values_list('accession_number', flat=True))
print(f"\n✓ Total books in catalog: {len(all_books)}")

# Get all scans for this session
all_scans = BookScan.objects.filter(session=session)
print(f"✓ Total scans in session: {all_scans.count()}")

# Count scanned identifiers (what was actually scanned)
scanned_identifiers = set(all_scans.values_list('scanned_identifier', flat=True))
print(f"✓ Unique accession numbers scanned: {len(scanned_identifiers)}")

# Count VALID scans (matched to catalog)
valid_scans_count = all_scans.filter(is_valid=True).count()
invalid_scans_count = all_scans.filter(is_valid=False).count()
print(f"✓ Valid scans (matched to catalog): {valid_scans_count}")
print(f"✓ Invalid scans (NOT in catalog): {invalid_scans_count}")

# Get scanned books CORRECTLY (using scanned_identifier for valid scans)
scanned_books_correct = set(
    all_scans.filter(is_valid=True).values_list('scanned_identifier', flat=True)
)
print(f"\n✓ Correctly scanned books: {len(scanned_books_correct)}")

# Get scanned books INCORRECTLY (old way using book__accession_number)
scanned_books_incorrect = set(
    all_scans.filter(is_valid=True).values_list('book__accession_number', flat=True)
)
print(f"✓ Incorrectly scanned books (old query): {len(scanned_books_incorrect)}")

# Calculate missing books - CORRECT WAY
missing_books_correct = all_books - scanned_books_correct
print(f"\n✓ Missing books (CORRECT): {len(missing_books_correct)}")

# Calculate missing books - INCORRECT WAY
missing_books_incorrect = all_books - scanned_books_incorrect
print(f"✓ Missing books (INCORRECT): {len(missing_books_incorrect)}")

# Show the difference
difference = len(missing_books_incorrect) - len(missing_books_correct)
if difference > 0:
    print(f"\n⚠️  ISSUE DETECTED: Old query shows {difference} MORE missing books than actual!")
    print(f"   This causes double-counting of uploaded/scanned books")
    
    # Show examples of duplicates
    duplicates = missing_books_incorrect - missing_books_correct
    print(f"\n   Books counted as 'missing' but actually scanned: {list(duplicates)[:5]}")
else:
    print(f"\n✅ No discrepancy found")

# Get extra books (scanned but not in catalog)
extra_books = set(all_scans.filter(is_valid=False).values_list('scanned_identifier', flat=True).distinct())
print(f"\n✓ Extra books (scanned but not in catalog): {len(extra_books)}")

# Verification: scanned + missing + extra should equal catalog
print(f"\n[VERIFICATION]")
print(f"Scanned + Missing = {len(scanned_books_correct)} + {len(missing_books_correct)} = {len(scanned_books_correct) + len(missing_books_correct)}")
print(f"Total in catalog = {len(all_books)}")
if len(scanned_books_correct) + len(missing_books_correct) == len(all_books):
    print(f"✅ Calculation is CORRECT")
else:
    print(f"❌ Calculation is WRONG")

print("\n" + "=" * 80)
