"""
Signal handlers for automatic notification creation
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from verification.models import FacultyAssignment, BookScan, VerificationSession
from reports.models import Report
from .utils import notify_user, notify_office_staff, notify_admins


@receiver(post_save, sender=FacultyAssignment)
def notify_faculty_assignment(sender, instance, created, **kwargs):
    """Notify faculty when they are assigned to a verification session"""
    if created:
        notify_user(
            instance.faculty,
            f'You have been assigned to verification session: {instance.session.name}',
            link='/verification/scanner/'
        )


@receiver(post_save, sender=VerificationSession)
def notify_session_created(sender, instance, created, **kwargs):
    """Notify office staff when a new verification session is created"""
    if created:
        notify_office_staff(
            f'New verification session created: {instance.name}',
            link=f'/verification/session/{instance.pk}/'
        )


@receiver(post_save, sender=Report)
def notify_report_status_change(sender, instance, created, **kwargs):
    """Notify relevant users when report status changes"""
    if not created and instance.status:
        # For simplicity, we'll only notify on specific statuses
        # A more robust implementation would track previous status
        if instance.status == 'PENDING_APPROVAL':
            # Notify admins that a report is ready for approval
            notify_admins(
                f'Report "{instance.title}" is pending approval',
                link=f'/reports/detail/{instance.pk}/'
            )
        elif instance.status == 'APPROVED' and instance.reviewed_at:
            # Notify the report creator that it was approved
            notify_user(
                instance.generated_by,
                f'Your report "{instance.title}" has been approved',
                link=f'/reports/detail/{instance.pk}/'
            )
        elif instance.status == 'REJECTED' and instance.reviewed_at:
            # Notify the report creator that it was rejected
            notify_user(
                instance.generated_by,
                f'Your report "{instance.title}" has been rejected',
                link=f'/reports/detail/{instance.pk}/'
            )
