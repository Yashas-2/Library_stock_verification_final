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
from notifications.models import Notification

def test_quick_assign(session_id, num_faculty=30):
    """Test the quick-assign logic without admin."""
    try:
        session = VerificationSession.objects.get(pk=session_id)
    except VerificationSession.DoesNotExist:
        print(f'Session {session_id} not found')
        return
    
    print(f'Testing quick-assign for: {session.name} (ID: {session.id})')
    print(f'Number to assign: {num_faculty}\n')
    
    # Get all STAFF faculty ordered by joining_date DESC (newest first)
    all_staff = User.objects.filter(role='STAFF', is_active=True).order_by('-joining_date')
    
    # Get already assigned faculty IDs for this session
    already_assigned_ids = FacultyAssignment.objects.filter(
        session=session, is_active=True
    ).values_list('faculty_id', flat=True)
    
    # Filter to only unassigned faculty and limit to num_faculty
    available_faculty = all_staff.exclude(id__in=already_assigned_ids)[:num_faculty]
    
    print(f'Already assigned: {len(already_assigned_ids)}')
    print(f'Available to assign: {available_faculty.count()}')
    print(f'Will assign: {min(num_faculty, available_faculty.count())}\n')
    
    total_assigned = 0
    admin_user = User.objects.filter(role='ADMIN').first()
    
    for faculty in available_faculty:
        try:
            if not FacultyAssignment.objects.filter(
                session=session, faculty=faculty, is_active=True
            ).exists():
                assignment = FacultyAssignment.objects.create(
                    session=session,
                    faculty=faculty,
                    assigned_by=admin_user
                )
                try:
                    Notification.objects.create(
                        recipient=faculty,
                        message=f'You have been auto-assigned to verification session: {session.name}',
                        link='/verification/scanner/'
                    )
                except Exception:
                    pass
                
                total_assigned += 1
                print(f'✓ Assigned: {faculty.username} (joined: {faculty.joining_date})')
        except Exception as e:
            print(f'✗ Error assigning {faculty.username}: {e}')
    
    print(f'\n✓ Total assigned: {total_assigned}')
    print(f'✓ Session now has: {FacultyAssignment.objects.filter(session=session, is_active=True).count()} faculty')

if __name__ == '__main__':
    # Test with first session
    session = VerificationSession.objects.first()
    if session:
        test_quick_assign(session.id, num_faculty=10)
    else:
        print('No sessions found')
