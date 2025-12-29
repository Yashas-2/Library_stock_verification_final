from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import User
from books.models import Book
from verification.models import VerificationSession
from django.utils import timezone
from datetime import timedelta

User = get_user_model()

class Command(BaseCommand):
    help = 'Creates sample data for the library system.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Creating sample data..."))

        # Create Admin User
        admin, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@library.edu',
                'first_name': 'System',
                'last_name': 'Administrator',
                'role': 'ADMIN',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            admin.set_password('admin123')
            admin.save()
            self.stdout.write(self.style.SUCCESS("✓ Admin user created (username: admin, password: admin123)"))

        # Create Office User (Librarian)
        librarian, created = User.objects.get_or_create(
            username='librarian',
            defaults={
                'email': 'librarian@library.edu',
                'first_name': 'John',
                'last_name': 'Librarian',
                'role': 'OFFICE',
                'employee_id': 'LIB001',
                'department': 'Library',
                'joining_date': timezone.now().date() - timedelta(days=730)
            }
        )
        if created:
            librarian.set_password('librarian123')
            librarian.save()
            self.stdout.write(self.style.SUCCESS("✓ Librarian user created (username: librarian, password: librarian123)"))

        # Create Faculty Users
        faculty_data = [
            ('faculty1', 'Alice', 'Johnson', 'Computer Science', 30),
            ('faculty2', 'Bob', 'Smith', 'Mathematics', 60),
            ('faculty3', 'Carol', 'Williams', 'Physics', 90),
            ('faculty4', 'David', 'Brown', 'Chemistry', 120),
            ('faculty5', 'Emma', 'Davis', 'Biology', 150),
        ]

        for username, first_name, last_name, dept, days_ago in faculty_data:
            faculty, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': f'{username}@library.edu',
                    'first_name': first_name,
                    'last_name': last_name,
                    'role': 'STAFF',
                    'employee_id': f'FAC{username[-1:].zfill(3)}',
                    'department': dept,
                    'joining_date': timezone.now().date() - timedelta(days=days_ago),
                    'is_active_verifier': True
                }
            )
            if created:
                faculty.set_password('faculty123')
                faculty.save()
                self.stdout.write(self.style.SUCCESS(f"✓ Faculty user created: {first_name} {last_name} ({username})"))

        # Create Sample Books
        book_data = [
            ('BK001', 'Introduction to Python Programming', 'John Doe', 'Tech Publishers', '2023'),
            ('BK002', 'Data Structures and Algorithms', 'Jane Smith', 'CS Books Inc', '2022'),
            ('BK003', 'Web Development Fundamentals', 'Mike Johnson', 'Web Press', '2023'),
            ('BK004', 'Database Management Systems', 'Sarah Williams', 'DB Publishers', '2021'),
            ('BK005', 'Machine Learning Basics', 'Robert Brown', 'AI Press', '2023'),
            ('BK006', 'Computer Networks', 'Emily Davis', 'Network Books', '2022'),
            ('BK007', 'Operating Systems Concepts', 'David Wilson', 'OS Publishers', '2021'),
            ('BK008', 'Software Engineering', 'Lisa Anderson', 'SE Press', '2023'),
            ('BK009', 'Artificial Intelligence', 'James Taylor', 'AI Books', '2022'),
            ('BK010', 'Cyber Security Fundamentals', 'Maria Garcia', 'Security Press', '2023'),
        ]

        for acc_no, title, author, publisher, year in book_data:
            book, created = Book.objects.get_or_create(
                accession_number=acc_no,
                defaults={
                    'title': title,
                    'authors': author,
                    'publisher': publisher,
                    'year_of_publication': year,
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"✓ Book created: {title}"))

        # Create Verification Session
        session, created = VerificationSession.objects.get_or_create(
            name='Annual Stock Verification 2024',
            defaults={
                'description': 'Annual library stock verification for the year 2024',
                'start_date': timezone.now(),
                'status': 'ACTIVE',
                'created_by': librarian
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"✓ Verification session created: {session.name}"))

        self.stdout.write(self.style.SUCCESS("" + "="*60))
        self.stdout.write(self.style.SUCCESS("Sample data creation completed!"))
        self.stdout.write(self.style.SUCCESS("="*60))
        self.stdout.write(self.style.WARNING("Login Credentials:"))
        self.stdout.write(self.style.WARNING("-" * 60))
        self.stdout.write(self.style.WARNING("Admin:      username=admin, password=admin123"))
        self.stdout.write(self.style.WARNING("Librarian:  username=librarian, password=librarian123"))
        self.stdout.write(self.style.WARNING("Faculty:    username=faculty1-5, password=faculty123"))
        self.stdout.write(self.style.WARNING("="*60))