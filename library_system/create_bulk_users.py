"""
Bulk User Creation Script
python manage.py shell < create_bulk_users.py
"""

from accounts.models import User
from django.utils import timezone
from django.db.models import Max
from datetime import timedelta

# Department list
departments = [
    'Computer Science', 'Mathematics', 'Physics', 'Chemistry',
    'Biology', 'English', 'History', 'Economics', 'Commerce',
    'Mechanical Engineering', 'Civil Engineering', 'Electronics'
]

# Find the highest existing employee_id to ensure uniqueness
max_employee_id = User.objects.filter(employee_id__startswith='FAC').aggregate(Max('employee_id'))['employee_id__max']
if max_employee_id:
    # Extract the numeric part and increment
    start_index = int(max_employee_id[3:]) + 1
else:
    start_index = 1 # Start from 1 if no FAC employee_ids exist

print("Creating bulk faculty users...")

for i in range(start_index, start_index + 20):  # Create 20 more faculty members
    dept = departments[(i - start_index) % len(departments)]
    username = f'faculty{i}'

    faculty, created = User.objects.get_or_create(
        username=username,
        defaults={
            'email': f'{username}@library.edu',
            'first_name': f'Faculty{i}',
            'last_name': f'Member{i}',
            'role': 'STAFF',
            'employee_id': f'FAC{str(i).zfill(3)}',
            'department': dept,
            'joining_date': timezone.now().date() - timedelta(days=(i - start_index + 1)*15),
            'is_active_verifier': True
        }
    )

    if created:
        faculty.set_password('faculty123')
        faculty.save()
        print(f"✓ Created: {username} - {dept}")

print("Bulk user creation completed!")
print("All users have password: faculty123")