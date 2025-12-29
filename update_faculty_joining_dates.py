import os
import sys
import django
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

# Joining dates from the attached file (in order: faculty1 to faculty59)
JOINING_DATES = [
    "07/11/1994",
    "16/08/2018",
    "11/08/2022",
    "26/05/2024",
    "27/09/2024",
    "31/08/2024",
    "14/05/2025",
    "16/04/1997",
    "25/09/1991",
    "16/10/1998",
    "19/04/1997",
    "07/04/2003",
    "23/02/2015",
    "27/10/2017",
    "06/10/2022",
    "11/02/2012",
    "23/08/2015",
    "26/08/2019",
    "23/12/2020",
    "14/12/2020",
    "25/06/2021",
    "23/08/2021",
    "25/06/2021",
    "23/08/2021",
    "25/06/2021",
    "26/08/2021",
    "30/09/2023",
    "30/08/2023",
    "04/11/2024",
    "01/08/2016",
    "05/05/1997",
    "16/04/1997",
    "16/04/1997",
    "13/03/2022",
    "10/09/2014",
    "01/04/2000",
    "12/03/2004",
    "29/07/2004",
    "08/12/2017",
    "20/08/2013",
    "19/08/2013",
    "23/03/2013",
    "11/08/2016",
    "22/08/2019",
    "23/08/2019",
    "31/03/2021",
    "18/08/2021",
    "17/06/2021",
    "04/09/2021",
    "26/08/2021",
]

def parse_date(date_str):
    """Parse date string in DD/MM/YYYY format."""
    try:
        return datetime.strptime(date_str.strip(), '%d/%m/%Y').date()
    except Exception as e:
        print(f"Error parsing date '{date_str}': {e}")
        return None

def update_faculty_joining_dates():
    """Update faculty users with joining dates."""
    updated = 0
    errors = []
    
    for idx, date_str in enumerate(JOINING_DATES, start=1):
        try:
            username = f'faculty{idx}'
            joining_date = parse_date(date_str)
            
            if not joining_date:
                errors.append(f'Faculty {idx} ({username}): Invalid date format "{date_str}"')
                continue
            
            user = User.objects.get(username=username)
            user.joining_date = joining_date
            user.save()
            
            updated += 1
            print(f'✓ Updated: {username} → joining_date: {joining_date}')
        
        except User.DoesNotExist:
            errors.append(f'Faculty {idx}: User {username} not found')
            print(f'✗ User {username} not found')
        
        except Exception as e:
            errors.append(f'Faculty {idx} ({username}): {str(e)}')
            print(f'✗ Error updating {username}: {str(e)}')
    
    return updated, errors

if __name__ == '__main__':
    print('=' * 80)
    print('FACULTY JOINING DATE UPDATE')
    print('=' * 80)
    print(f'\nTotal joining dates to process: {len(JOINING_DATES)}\n')
    
    updated, errors = update_faculty_joining_dates()
    
    print(f'\n{"-" * 80}')
    print(f'Summary:')
    print(f'  Updated: {updated} faculty')
    print(f'  Errors: {len(errors)} rows')
    
    if errors:
        print(f'\nErrors:')
        for error in errors[:10]:
            print(f'  - {error}')
    
    print('=' * 80)
