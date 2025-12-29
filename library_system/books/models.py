from django.db import models
from django.utils import timezone

class Book(models.Model):
    """
    Master Book Catalog
    Structure based on requirements (Accession No, Authors, Title)
    """
    accession_number = models.CharField(max_length=50, unique=True, db_index=True)
    title = models.CharField(max_length=500)
    authors = models.CharField(max_length=500)
    publisher = models.CharField(max_length=200, blank=True)
    year_of_publication = models.CharField(max_length=4, blank=True)
    isbn = models.CharField(max_length=20, blank=True)
    edition = models.CharField(max_length=50, blank=True)
    pages = models.CharField(max_length=10, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    location = models.CharField(max_length=100, blank=True)
    
    # Metadata
    date_added = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['accession_number']
        verbose_name = 'Book'
        verbose_name_plural = 'Books'
    
    def __str__(self):
        return f"{self.accession_number} - {self.title}"


class BookUpload(models.Model):
    """
    Track master catalog uploads
    """
    uploaded_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True)
    upload_date = models.DateTimeField(auto_now_add=True)
    file = models.FileField(upload_to='uploads/books/')
    total_records = models.IntegerField(default=0)
    successful_imports = models.IntegerField(default=0)
    failed_imports = models.IntegerField(default=0)
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-upload_date']
    
    def __str__(self):
        return f"Upload by {self.uploaded_by} on {self.upload_date.strftime('%Y-%m-%d %H:%M')}"