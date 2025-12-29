from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.views import LoginView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, DetailView, TemplateView, CreateView, UpdateView
from django.contrib import messages
from django.db.models import Q, Count
from django.urls import reverse_lazy
from django.utils import timezone
from django.http import JsonResponse

from .models import User, FacultyInvitation
from .forms import UserProfileEditForm
from verification.models import FacultyAssignment, BookScan, VerificationSession
from books.models import Book
from reports.models import Report
from notifications.models import Notification


class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        return reverse_lazy('accounts:dashboard')
    
    def form_invalid(self, form):
        messages.error(self.request, 'Invalid username or password')
        return super().form_invalid(form)


class DashboardView(LoginRequiredMixin, TemplateView):
    """
    Role-based dashboard router
    """
    def get_template_names(self):
        user = self.request.user
        if user.is_admin:
            return ['dashboard/admin_dashboard.html']
        elif user.is_office:
            return ['dashboard/office_dashboard.html']
        else:
            return ['dashboard/staff_dashboard.html']
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Common statistics
        context['total_books'] = Book.objects.filter(is_active=True).count()
        context['active_sessions'] = VerificationSession.objects.filter(status='ACTIVE').count()
        
        if user.is_admin:
            # Admin-specific data
            context['total_faculty'] = User.objects.filter(role='STAFF').count()
            context['pending_reports'] = Report.objects.filter(status='PENDING_APPROVAL').count()
            context['recent_reports'] = Report.objects.all()[:5]
            context['all_scans'] = BookScan.objects.all().count()
            
        elif user.is_office:
            # Office/Librarian-specific data
            context['active_faculty'] = User.objects.filter(role='STAFF', is_active_verifier=True).count()
            context['pending_invitations'] = FacultyInvitation.objects.filter(status='PENDING').count()
            context['draft_reports'] = Report.objects.filter(status='DRAFT').count()
            context['recent_uploads'] = Book.objects.all()[:10]
            context['recent_scans'] = BookScan.objects.all()[:10]
            # Provide active verification sessions for display on dashboard
            context['verification_sessions'] = VerificationSession.objects.filter(status='ACTIVE').order_by('-start_date')[:5]
            
        else:
            # Staff/Faculty-specific data
            my_assignments = FacultyAssignment.objects.filter(faculty=user, is_active=True).select_related('session')
            assignment = my_assignments.first()

            context['my_assignments'] = my_assignments
            context['all_assignments'] = FacultyAssignment.objects.filter(faculty=user)
            context['current_assignment'] = assignment
            
            total_scans = 0
            scans_today = 0
            progress = 0.0

            if assignment:
                # Correctly calculate total unique valid scans for THIS session
                total_scans = BookScan.objects.filter(
                    session=assignment.session,
                    is_valid=True
                ).values('scanned_identifier').distinct().count()

                # Scans today can still reflect the total activity for the day
                scans_today = BookScan.objects.filter(
                    session=assignment.session,
                    faculty=user,
                    scan_timestamp__date=timezone.now().date()
                ).values('scanned_identifier').distinct().count()

                # Correctly calculate progress percentage based on unique books
                total_books_in_catalog = Book.objects.filter(is_active=True).count()
                if total_books_in_catalog > 0:
                    progress = round((total_scans / total_books_in_catalog) * 100, 2)

            context['my_total_scans'] = total_scans
            context['my_scans_today'] = scans_today
            context['progress_percentage'] = progress
            
            context['pending_invitations'] = FacultyInvitation.objects.filter(
                faculty=user,
                status='PENDING'
            ).count()
            
            # Get unread notifications for faculty
            context['unread_notifications'] = Notification.objects.filter(
                recipient=user,
                is_read=False
            ).order_by('-timestamp')[:5]
            context['unread_notification_count'] = context['unread_notifications'].count()
            
            # Get pending invitations list
            context['invitations_list'] = FacultyInvitation.objects.filter(
                faculty=user,
                status='PENDING'
            )[:5]
        
        return context


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'accounts/profile.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        context['total_scans'] = BookScan.objects.filter(faculty=user).count()
        context['assignments'] = FacultyAssignment.objects.filter(faculty=user)
        context['invitations'] = FacultyInvitation.objects.filter(faculty=user)
        
        return context


class ProfileEditView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileEditForm
    template_name = 'accounts/profile_edit.html'
    success_url = reverse_lazy('accounts:profile')

    def get_object(self):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, "Your profile has been updated successfully.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Edit Profile'
        return context


class FacultyListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = User
    template_name = 'accounts/faculty_list.html'
    context_object_name = 'faculty_list'
    paginate_by = 20
    
    def test_func(self):
        return self.request.user.is_office or self.request.user.is_admin
    
    def get_queryset(self):
        queryset = User.objects.filter(role='STAFF')
        
        # Search functionality
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search) |
                Q(employee_id__icontains=search) |
                Q(department__icontains=search)
            )
        
        # Filter by department
        department = self.request.GET.get('department', '')
        if department:
            queryset = queryset.filter(department=department)
        
        # Filter by active verifiers
        if self.request.GET.get('active_only') == 'true':
            queryset = queryset.filter(is_active_verifier=True)
        
        # Sort by joining date (ascending - new faculty first)
        return queryset.order_by('joining_date', 'first_name')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['departments'] = User.objects.filter(
            role='STAFF'
        ).values_list('department', flat=True).distinct()
        context['search_query'] = self.request.GET.get('search', '')
        return context


class FacultyDetailView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    model = User
    template_name = 'accounts/faculty_detail.html'
    context_object_name = 'faculty'
    
    def test_func(self):
        return self.request.user.is_office or self.request.user.is_admin
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        faculty = self.object
        
        context['assignments'] = FacultyAssignment.objects.filter(faculty=faculty)
        context['total_scans'] = BookScan.objects.filter(faculty=faculty).count()
        context['invitations'] = FacultyInvitation.objects.filter(faculty=faculty)
        
        return context


class FacultyCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = User
    form_class = UserProfileEditForm
    template_name = 'accounts/profile_edit.html'
    success_url = reverse_lazy('accounts:faculty_list')
    
    def test_func(self):
        return self.request.user.is_office
    
    def form_valid(self, form):
        form.instance.role = 'STAFF'
        messages.success(self.request, 'Faculty member created successfully.')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add New Faculty'
        return context


class InviteFacultyView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = FacultyInvitation
    template_name = 'accounts/invite_faculty.html'
    fields = ['faculty', 'notes']
    success_url = reverse_lazy('accounts:faculty_list')
    
    def test_func(self):
        return self.request.user.is_office
    
    def form_valid(self, form):
        form.instance.invited_by = self.request.user
        messages.success(self.request, f'Invitation sent to {form.instance.faculty.get_full_name()}')
        return super().form_valid(form)
    
    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Only show faculty who are not currently active verifiers
        form.fields['faculty'].queryset = User.objects.filter(
            role='STAFF',
            is_active_verifier=False
        ).order_by('joining_date')
        return form


class InvitationListView(LoginRequiredMixin, ListView):
    model = FacultyInvitation
    template_name = 'accounts/invitation_list.html'
    context_object_name = 'invitations'
    paginate_by = 20
    
    def get_queryset(self):
        user = self.request.user
        if user.is_office or user.is_admin:
            return FacultyInvitation.objects.all()
        else:
            return FacultyInvitation.objects.filter(faculty=user)


@login_required
def respond_to_invitation(request, pk):
    """
    Faculty responds to verification invitation
    """
    invitation = get_object_or_404(FacultyInvitation, pk=pk, faculty=request.user)
    
    if request.method == 'POST':
        response = request.POST.get('response')
        if response in ['ACCEPTED', 'DECLINED']:
            invitation.status = response
            invitation.response_date = timezone.now()
            invitation.save()
            
            if response == 'ACCEPTED':
                request.user.is_active_verifier = True
                request.user.save()
                messages.success(request, 'You have accepted the verification invitation.')
            else:
                messages.info(request, 'You have declined the invitation.')
            
            return redirect('accounts:invitation_list')
    
    return render(request, 'accounts/respond_invitation.html', {'invitation': invitation})


@login_required
def toggle_faculty_status(request, pk):
    """
    Toggle faculty active verifier status (Office only)
    """
    if not request.user.is_office:
        messages.error(request, 'You do not have permission to perform this action.')
        return redirect('accounts:faculty_list')
    
    faculty = get_object_or_404(User, pk=pk, role='STAFF')
    faculty.is_active_verifier = not faculty.is_active_verifier
    faculty.save()
    
    status = 'activated' if faculty.is_active_verifier else 'deactivated'
    messages.success(request, f'{faculty.get_full_name()} has been {status} as a verifier.')
    
    return redirect('accounts:faculty_detail', pk=pk)


@login_required
def switch_active_session(request):
    """
    Switch the active session for a faculty member
    """
    if not request.user.is_staff_member:
        messages.error(request, 'You do not have permission to perform this action.')
        return redirect('accounts:dashboard')
    
    if request.method == 'POST':
        assignment_id = request.POST.get('assignment_id')
        if assignment_id:
            try:
                # Deactivate current active assignments
                FacultyAssignment.objects.filter(
                    faculty=request.user,
                    is_active=True
                ).update(is_active=False)
                
                # Activate the selected assignment
                assignment = get_object_or_404(
                    FacultyAssignment,
                    pk=assignment_id,
                    faculty=request.user
                )
                assignment.is_active = True
                assignment.save()
                
                messages.success(request, f'Active session switched to: {assignment.session.name}')
            except Exception as e:
                messages.error(request, f'Error switching session: {str(e)}')
        else:
            messages.error(request, 'No assignment selected.')
    
    return redirect('accounts:dashboard')