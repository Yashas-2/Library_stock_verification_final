from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

class User(AbstractUser):
    """
    Custom User Model with role-based access
    """
    ROLE_CHOICES = (
        ('ADMIN', 'Admin (Head of Institution)'),
        ('OFFICE', 'Office (Librarian)'),
        ('STAFF', 'Staff (Faculty)'),
    )
    
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='STAFF')
    employee_id = models.CharField(max_length=50, unique=True, null=True, blank=True)
    department = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    joining_date = models.DateField(null=True, blank=True)
    is_active_verifier = models.BooleanField(default=False)
    profile_picture = models.ImageField(upload_to='profiles/', null=True, blank=True)
    must_change_password = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['joining_date', 'first_name']
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.username
    
    @property
    def is_admin(self):
        return self.role == 'ADMIN'
    
    @property
    def is_office(self):
        return self.role == 'OFFICE'
    
    @property
    def is_staff_member(self):
        return self.role == 'STAFF'


class FacultyInvitation(models.Model):
    """
    Track faculty invitations for verification duty
    """
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('DECLINED', 'Declined'),
    )
    
    faculty = models.ForeignKey(User, on_delete=models.CASCADE, related_name='invitations')
    invited_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='sent_invitations')
    invitation_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    response_date = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-invitation_date']
    
    def __str__(self):
        return f"Invitation to {self.faculty.get_full_name()} - {self.status}"