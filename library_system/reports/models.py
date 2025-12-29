from django.db import models

# Create your models here.
from django.db import models
from django.utils import timezone
from accounts.models import User
from verification.models import VerificationSession

class Report(models.Model):
    """
    Generated verification reports
    """
    STATUS_CHOICES = (
        ('DRAFT', 'Draft'),
        ('PENDING_APPROVAL', 'Pending Approval'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    )
    
    REPORT_TYPE_CHOICES = (
        ('COMPREHENSIVE', 'Comprehensive Report'),
        ('MISSING_BOOKS', 'Missing Books Report'),
        ('EXTRA_BOOKS', 'Extra Books Report'),
        ('SCANNED_BOOKS', 'Scanned Books Report'),
    )
    
    session = models.ForeignKey(VerificationSession, on_delete=models.CASCADE, related_name='reports')
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES, default='COMPREHENSIVE')
    title = models.CharField(max_length=300)
    
    # Status and workflow
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    generated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='generated_reports')
    generated_at = models.DateTimeField(auto_now_add=True)
    
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_reports')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    
    # Report data (statistics)
    total_books_in_catalog = models.IntegerField(default=0)
    total_books_scanned = models.IntegerField(default=0)
    total_missing_books = models.IntegerField(default=0)
    total_extra_books = models.IntegerField(default=0)
    
    # Files (only Excel now)
    excel_file = models.FileField(upload_to='reports/excel/', null=True, blank=True)
    
    class Meta:
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"{self.title} - {self.get_status_display()}"


class ReportAttachment(models.Model):
    """
    Additional attachments for reports (faculty allotment orders, etc.)
    """
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name='attachments')
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='reports/attachments/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    def __str__(self):
        return f"{self.title} - {self.report.title}"