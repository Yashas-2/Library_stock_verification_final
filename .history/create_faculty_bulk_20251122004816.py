import os
import sys
import django
import csv
from pathlib import Path
from datetime import datetime

# Setup Django
PROJECT_ROOT = Path(__file__).resolve().parent
DJANGO_PROJECT_DIR = PROJECT_ROOT / 'library_system'
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(DJANGO_PROJECT_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'library_system.settings')
django.setup()

from accounts.models import User
import openpyxl

# Faculty data from the attached file
FACULTY_DATA = [
    {"name": "B C RAVI", "designation": "ASSOCIATE PROFESSOR", "department": "CHEMISTRY"},
    {"name": "Dr C B PRADEEP KUMAR", "designation": "ASST PROFESSOR", "department": "CHEMISTRY"},
    {"name": "Dr PREETHAM R", "designation": "ASST PROFESSOR", "department": "CHEMISTRY"},
    {"name": "CHARINI NA", "designation": "ASST PROFESSOR", "department": "CHEMISTRY"},
    {"name": "Dr SAMSKRUTHI K P", "designation": "ASST PROFESSOR", "department": "CHEMISTRY"},
    {"name": "DHANUSHREE K", "designation": "ASST PROFESSOR", "department": "CHEMISTRY"},
    {"name": "DHARMASHREE A S", "designation": "ASST PROFESSOR", "department": "CHEMISTRY"},
    {"name": "Dr JS NAGARJUNAN", "designation": "PROFES SOR", "department": "CIVIL"},
    {"name": "K S MANJUNATH", "designation": "ASSOCIATE PROFESSOR", "department": "CIVIL"},
    {"name": "Dr MOHAN ANAND CHAVAN", "designation": "PROFES SOR", "department": "CIVIL"},
    {"name": "SUMANA JAYA PRAKASH", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "B S DAKSHAYINI", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "Dr KISHOR KUMAR S", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "INDRAMAHI G", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "DR MURALIDHAR N", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "DR C RADHI", "designation": "ASSOCIATE PROFESSOR", "department": "CIVIL"},
    {"name": "SUPRIYA M J", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "CHETTHAN KUMAR N T", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "LAVANYA H D", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "AMRUTHA D S", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "CHANDJNI M S", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "HEMATHI R", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "NUDISHREE", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "SRI HEMANTH", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "RASHMI B R", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "NARJUN NAYAK R K", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "KRISHNA SWAROOP C D", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "SOUNDA B B", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "MADHUSHREE C", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "SAHANA B S", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "TAPASVI H V", "designation": "ASST PROFESSOR", "department": "CIVIL"},
    {"name": "DR H VEERABHAIJU", "designation": "VISITING PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "DR J CHANDRIKA", "designation": "PROFES SOR", "department": "COMP SCIENCE"},
    {"name": "Dr A EJETHA KRISHNAN", "designation": "PROFES SOR", "department": "COMP SCIENCE"},
    {"name": "H V SHASHIDHARA", "designation": "ASSOCIATE PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "Dr JEVITH KUMAR H M", "designation": "ASSOCIATE PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "Dr KAVASIR M N", "designation": "ASSOCIATE PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "R E MAHABALE", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "K S PRASANANA", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "Dr P SHIVRAJ", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "A M VINOD", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "N T VASANTH KUMAR", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "KEERTHI K S", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "AYESHA SIDIQUE", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "TEJONIDHI M R", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "SHOBHA CHADRA K", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "HARSHITHA S", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "HITHYASHREE R", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "CHANDANA H M", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "MADHU C K", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "NAYANA R", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "NAVIKUMAR B N", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "NIVYASHREE R", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "SHRUTHI R K", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "PRAPULLA KUMAR M S", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "INDIRA H M", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "ANANYA A", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "CHARITHAO D", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
    {"name": "BIMBA PRASAD", "designation": "ASST PROFESSOR", "department": "COMP SCIENCE"},
]

def create_faculty_users():
    """Create faculty users with usernames faculty1, faculty2, etc. and passwords faculty1@123, etc."""
    created_users = []
    errors = []
    
    for idx, faculty in enumerate(FACULTY_DATA, start=1):
        try:
            name = faculty.get('name', '').strip()
            department = faculty.get('department', '').strip()
            designation = faculty.get('designation', '').strip()
            
            # Parse name into first and last name
            name_parts = name.split()
            first_name = name_parts[0] if name_parts else f'Faculty{idx}'
            last_name = ' '.join(name_parts[1:]) if len(name_parts) > 1 else f'User{idx}'
            
            username = f'faculty{idx}'
            password = f'faculty{idx}@123'
            email = f'faculty{idx}@institution.edu'
            
            # Check if user already exists
            if User.objects.filter(username=username).exists():
                errors.append(f'Row {idx}: Username {username} already exists')
                continue
            
            # Create user
            user = User.objects.create(
                username=username,
                first_name=first_name,
                last_name=last_name,
                email=email,
                department=department,
                role='STAFF',
                is_active=True,
                must_change_password=False
            )
            
            # Set password
            user.set_password(password)
            user.save()
            
            created_users.append({
                'faculty_number': idx,
                'username': username,
                'password': password,
                'first_name': first_name,
                'last_name': last_name,
                'full_name': name,
                'email': email,
                'department': department,
                'designation': designation
            })
            
            print(f'✓ Created: {username}')
        
        except Exception as e:
            errors.append(f'Row {idx}: {str(e)}')
            print(f'✗ Error at row {idx}: {str(e)}')
    
    return created_users, errors

def generate_credentials_report(created_users):
    """Generate a CSV report with username and password for all created users."""
    output_path = Path(__file__).resolve().parents[1] / 'faculty_credentials.csv'
    
    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['Faculty #', 'Username', 'Password', 'Full Name', 'Email', 'Department', 'Designation']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for user in created_users:
                writer.writerow({
                    'Faculty #': user['faculty_number'],
                    'Username': user['username'],
                    'Password': user['password'],
                    'Full Name': user['full_name'],
                    'Email': user['email'],
                    'Department': user['department'],
                    'Designation': user['designation']
                })
        
        print(f'\n✓ Credentials report saved to: {output_path}')
        return output_path
    
    except Exception as e:
        print(f'✗ Error generating report: {e}')
        return None

if __name__ == '__main__':
    print('=' * 80)
    print('FACULTY USER BULK CREATION')
    print('=' * 80)
    print(f'\nTotal faculty to create: {len(FACULTY_DATA)}\n')
    
    # Create users
    created_users, errors = create_faculty_users()
    
    print(f'\n{"-" * 80}')
    print(f'Summary:')
    print(f'  Created: {len(created_users)} users')
    print(f'  Errors: {len(errors)} rows')
    
    if errors:
        print(f'\nErrors (first 10):')
        for error in errors[:10]:
            print(f'  - {error}')
    
    # Generate report
    if created_users:
        report_path = generate_credentials_report(created_users)
        print(f'\n✓ All faculty users created successfully!')
        print(f'\nCredentials saved to: {report_path}')
    
    print('=' * 80)
