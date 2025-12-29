#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'library_system.settings')
django.setup()

from reports.models import Report
from reports.utils import generate_report_excel

# Get the latest report
try:
    report = Report.objects.latest('id')
    print(f"Testing report generation for Report ID: {report.id}")
    print(f"Report: {report.title}")
    
    result = generate_report_excel(report)
    if result:
        print(f"✓ Excel generated successfully: {result}")
    else:
        print("✗ Excel generation returned None")
except Exception as e:
    import traceback
    print("✗ Error during Excel generation:")
    traceback.print_exc()
