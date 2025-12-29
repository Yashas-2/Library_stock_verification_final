from django.contrib import admin
from django.urls import path
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import VerificationSession, FacultyAssignment, BookScan

@admin.register(VerificationSession)
class VerificationSessionAdmin(admin.ModelAdmin):
    list_display = ['name', 'status', 'start_date', 'end_date', 'created_by', 'get_assigned_count']
    list_filter = ['status', 'start_date']
    search_fields = ['name', 'description']
    date_hierarchy = 'start_date'
    actions = ['auto_assign_faculty']
    change_form_template = 'admin/verification/verificationsession/change_form.html'
    
    def get_assigned_count(self, obj):
        """Display count of assigned faculty."""
        count = FacultyAssignment.objects.filter(session=obj, is_active=True).count()
        return count
    get_assigned_count.short_description = 'Faculty Assigned'
    
    def get_urls(self):
        """Add custom URL for quick auto-assign."""
        urls = super().get_urls()
        custom_urls = [
            path(
                '<int:session_id>/quick-assign/',
                self.admin_site.admin_view(self.quick_assign_view),
                name='verification_verificationsession_quick_assign',
            ),
        ]
        return custom_urls + urls
    
    def quick_assign_view(self, request, session_id):
        """Quick auto-assign endpoint."""
        from django.contrib.auth import get_user_model
        from notifications.models import Notification
        
        if request.method != 'POST':
            return JsonResponse({'error': 'Method not allowed'}, status=405)
        
        if not (request.user.is_admin or request.user.is_office):
            return JsonResponse({'error': 'Permission denied'}, status=403)
        
        try:
            session = VerificationSession.objects.get(pk=session_id)
        except VerificationSession.DoesNotExist:
            return JsonResponse({'error': 'Session not found'}, status=404)
        
        User = get_user_model()
        
        # Get the number of faculty to assign (defaults to 30)
        num_to_assign = int(request.POST.get('num_faculty', 30))
        if num_to_assign < 1:
            num_to_assign = 1
        
        total_assigned = 0
        errors = []
        
        try:
            # Get all STAFF faculty ordered by joining_date DESC (newest first)
            all_staff = User.objects.filter(
                role='STAFF',
                is_active=True
            ).order_by('-joining_date')
            
            # Get already assigned faculty IDs for this session
            already_assigned_ids = FacultyAssignment.objects.filter(
                session=session,
                is_active=True
            ).values_list('faculty_id', flat=True)
            
            # Filter to only unassigned faculty and limit to num_to_assign
            available_faculty = all_staff.exclude(id__in=already_assigned_ids)[:num_to_assign]
            
            for faculty in available_faculty:
                try:
                    # Double-check to avoid race conditions
                    if not FacultyAssignment.objects.filter(
                        session=session, faculty=faculty, is_active=True
                    ).exists():
                        FacultyAssignment.objects.create(
                            session=session,
                            faculty=faculty,
                            assigned_by=request.user
                        )
                        # Create notification for faculty
                        try:
                            Notification.objects.create(
                                recipient=faculty,
                                message=f'You have been auto-assigned to verification session: {session.name}',
                                link='/verification/scanner/'
                            )
                        except Exception:
                            pass  # Notification failed but assignment succeeded
                        
                        total_assigned += 1
                except Exception as e:
                    errors.append(str(e))
        
        except Exception as e:
            return JsonResponse({
                'error': f'Error during assignment: {str(e)}',
                'assigned': total_assigned
            }, status=500)
        
        return JsonResponse({
            'success': True,
            'assigned': total_assigned,
            'errors': len(errors),
            'message': f'Successfully assigned {total_assigned} faculty members.'
        })
    
    def has_add_permission(self, request):
        return request.user.is_admin or request.user.is_office
    
    def has_change_permission(self, request, obj=None):
        return request.user.is_admin or request.user.is_office
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_admin
    
    def has_view_permission(self, request, obj=None):
        return request.user.is_admin or request.user.is_office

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
        errors = []

        for session in queryset:
            try:
                # Get all STAFF faculty ordered by joining_date DESC (newest first)
                all_staff = User.objects.filter(
                    role='STAFF',
                    is_active=True
                ).order_by('-joining_date')

                # Get already assigned faculty IDs for this session
                already_assigned_ids = FacultyAssignment.objects.filter(
                    session=session,
                    is_active=True
                ).values_list('faculty_id', flat=True)

                # Filter to only unassigned faculty
                available_faculty = all_staff.exclude(id__in=already_assigned_ids)

                for faculty in available_faculty:
                    try:
                        # Double-check to avoid race conditions
                        if not FacultyAssignment.objects.filter(
                            session=session, faculty=faculty, is_active=True
                        ).exists():
                            FacultyAssignment.objects.create(
                                session=session,
                                faculty=faculty,
                                assigned_by=request.user
                            )
                            # Create notification for faculty
                            try:
                                Notification.objects.create(
                                    recipient=faculty,
                                    message=f'You have been auto-assigned to verification session: {session.name}',
                                    link='/verification/scanner/'
                                )
                            except Exception as notif_err:
                                pass  # Notification creation failed but assignment succeeded
                            
                            total_assigned += 1
                    except Exception as assign_err:
                        errors.append(f'Error assigning {faculty.username}: {str(assign_err)}')
                        
            except Exception as session_err:
                errors.append(f'Error processing session {session.name}: {str(session_err)}')

        # Show result message
        message_text = f'Auto-assigned {total_assigned} faculty members (ordered by newest joining date first).'
        if errors:
            message_text += f' Errors: {len(errors)}'
        
        self.message_user(request, message_text, messages.SUCCESS if total_assigned > 0 else messages.WARNING)
        
        if errors:
            for error in errors[:5]:
                self.message_user(request, f'⚠ {error}', messages.WARNING)

    auto_assign_faculty.short_description = 'Auto-assign all available faculty (newest first by joining date)'
    
    def get_actions(self, request):
        """Only allow auto-assign action for admin/office staff."""
        actions = super().get_actions(request)
        if not (request.user.is_admin or request.user.is_office):
            if 'auto_assign_faculty' in actions:
                del actions['auto_assign_faculty']
        return actions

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