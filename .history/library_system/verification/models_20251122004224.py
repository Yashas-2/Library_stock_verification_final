from django.db import models

# Create your models here.
from django.db import models
from django.utils import timezone
from accounts.models import User
from books.models import Book

class VerificationSession(models.Model):
    """
    Track verification periods/sessions
    """
    STATUS_CHOICES = (
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed'),
        ('ARCHIVED', 'Archived'),
    )
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.name} - {self.status}"


class FacultyAssignment(models.Model):
    """
    Assign faculty to verification sessions
    """
    session = models.ForeignKey(VerificationSession, on_delete=models.CASCADE, related_name='assignments')
    faculty = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assignments')
    assigned_date = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assignments_given')
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-faculty__joining_date', 'assigned_date']
        unique_together = ['session', 'faculty']
    
    def __str__(self):
        return f"{self.faculty.get_full_name()} - {self.session.name}"
    
    @property
    def scanned_count(self):
        return self.scans.count()
    
    @property
    def progress_percentage(self):
        total_books = Book.objects.filter(is_active=True).count()
        if total_books == 0:
            return 0
        return round((self.scanned_count / total_books) * 100, 2)


class BookScan(models.Model):
    """
    Record each book scan during verification
    """
    SCAN_METHOD_CHOICES = (
        ('BARCODE', 'Barcode Scanner'),
        ('CAMERA', 'Camera'),
        ('MANUAL', 'Manual Entry'),
        ('EXCEL_UPLOAD', 'Excel Upload'),
    )
    
    session = models.ForeignKey(VerificationSession, on_delete=models.CASCADE, related_name='scans')
    assignment = models.ForeignKey(FacultyAssignment, on_delete=models.CASCADE, related_name='scans')
    faculty = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scans')
    
    # Scanned book info
    scanned_identifier = models.CharField(max_length=50, db_index=True)  # Accession number scanned
    book = models.ForeignKey(Book, on_delete=models.SET_NULL, null=True, blank=True, related_name='scans')
    
    # Scan metadata
    scan_method = models.CharField(max_length=20, choices=SCAN_METHOD_CHOICES, default='BARCODE')
    scan_timestamp = models.DateTimeField(auto_now_add=True)
    is_valid = models.BooleanField(default=True)  # Is this a valid book in master catalog?
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-scan_timestamp']
        indexes = [
            models.Index(fields=['session', 'scanned_identifier']),
            models.Index(fields=['faculty', 'scan_timestamp']),
        ]
    
    def __str__(self):
        return f"Scan {self.scanned_identifier} by {self.faculty.get_full_name()}"
    
    def save(self, *args, **kwargs):
        # Auto-validate against master catalog (only if book is not already set)
        if not self.book_id and self.scanned_identifier:
            # Strip whitespace from identifier to improve matching
            cleaned_identifier = self.scanned_identifier.strip()
            try:
                self.book = Book.objects.get(accession_number__iexact=cleaned_identifier, is_active=True)
                self.is_valid = True
            except Book.DoesNotExist:
                self.is_valid = False
        elif self.book_id:
            # If book is already set, ensure is_valid is True
            self.is_valid = True
        super().save(*args, **kwargs)