from django.contrib import admin
from .models import VerificationSession, FacultyAssignment, BookScan

@admin.register(VerificationSession)
class VerificationSessionAdmin(admin.ModelAdmin):
    list_display = ['name', 'status', 'start_date', 'end_date', 'created_by']
    list_filter = ['status', 'start_date']
    search_fields = ['name', 'description']
    date_hierarchy = 'start_date'
    actions = ['auto_assign_faculty']

    def auto_assign_faculty(self, request, queryset):
        """
        Admin action to auto-assign all available STAFF faculty to selected sessions.
        Faculty are assigned in order of joining_date DESC (newest first).
        """
        from django.contrib.auth import get_user_model
        from notifications.models import Notification
        from django.contrib import messages

        User = get_user_model()
        total_assigned = 0

        for session in queryset:
            # Get all STAFF faculty ordered by joining_date DESC (newest first)
            available_faculty = User.objects.filter(
                role='STAFF',
                is_active=True
            ).exclude(
                assignments__session=session,
                assignments__is_active=True
            ).order_by('-joining_date')

            for faculty in available_faculty:
                # Create assignment if it doesn't already exist
                if not FacultyAssignment.objects.filter(
                    session=session, faculty=faculty, is_active=True
                ).exists():
                    FacultyAssignment.objects.create(
                        session=session,
                        faculty=faculty,
                        assigned_by=request.user
                    )
                    # Create notification for faculty
                    Notification.objects.create(
                        recipient=faculty,
                        message=f'You have been auto-assigned to verification session: {session.name}',
                        link='/verification/scanner/'
                    )
                    total_assigned += 1

        self.message_user(
            request,
            f'Auto-assigned {total_assigned} faculty members (ordered by newest joining date first).',
            messages.SUCCESS
        )

    auto_assign_faculty.short_description = 'Auto-assign all available faculty (newest first by joining date)'

@admin.register(FacultyAssignment)
class FacultyAssignmentAdmin(admin.ModelAdmin):
    list_display = ['faculty', 'session', 'assigned_date', 'assigned_by', 'is_active', 'scanned_count']
    list_filter = ['is_active', 'assigned_date', 'session']
    search_fields = ['faculty__first_name', 'faculty__last_name']
    date_hierarchy = 'assigned_date'

@admin.register(BookScan)
class BookScanAdmin(admin.ModelAdmin):
    list_display = ['scanned_identifier', 'faculty', 'session', 'is_valid', 'scan_method', 'scan_timestamp']
    list_filter = ['is_valid', 'scan_method', 'scan_timestamp']
    search_fields = ['scanned_identifier', 'faculty__first_name', 'faculty__last_name']
    date_hierarchy = 'scan_timestamp'