from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, DetailView, CreateView, TemplateView
from django.contrib import messages
from django.urls import reverse_lazy
from django.db.models import Q, Count
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
import json

from .models import VerificationSession, FacultyAssignment, BookScan
from accounts.models import User
from books.models import Book


class VerificationSessionListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = VerificationSession
    template_name = 'verification/session_list.html'
    context_object_name = 'sessions'
    paginate_by = 20
    
    def test_func(self):
        return self.request.user.is_office or self.request.user.is_admin
    
    def get_queryset(self):
        queryset = VerificationSession.objects.all()
        
        # Filter by status
        status = self.request.GET.get('status', '')
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-start_date')


class VerificationSessionCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = VerificationSession
    template_name = 'verification/session_create.html'
    fields = ['name', 'description', 'start_date']
    success_url = reverse_lazy('verification:session_list')
    
    def test_func(self):
        return self.request.user.is_office
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.status = 'ACTIVE'
        # Save the session first
        response = super().form_valid(form)
        messages.success(self.request, 'Verification session created successfully.')

        # Optional: auto-assign newest faculty to this session if requested
        try:
            auto_assign = self.request.POST.get('auto_assign', '').lower() in ['1', 'true', 'yes', 'on']
            assign_count = int(self.request.POST.get('assign_count', 30))
        except Exception:
            auto_assign = False
            assign_count = 30

        if auto_assign:
            session = self.object
            # Select newest joined active verifiers (newest first)
            candidates = User.objects.filter(role='STAFF', is_active_verifier=True).exclude(
                assignments__session=session,
                assignments__is_active=True
            ).order_by('-joining_date')[:assign_count]

            created_count = 0
            for faculty in candidates:
                if not FacultyAssignment.objects.filter(session=session, faculty=faculty, is_active=True).exists():
                    FacultyAssignment.objects.create(session=session, faculty=faculty, assigned_by=self.request.user)
                    created_count += 1

            if created_count:
                messages.success(self.request, f'Auto-assigned {created_count} faculty members to the session.')

        return response


class VerificationSessionDetailView(LoginRequiredMixin, DetailView):
    model = VerificationSession
    template_name = 'verification/session_detail.html'
    context_object_name = 'session'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session = self.object
        
        # Get assignments for this session
        context['assignments'] = FacultyAssignment.objects.filter(
            session=session
        ).select_related('faculty')
        
        # Statistics
        context['total_scans'] = BookScan.objects.filter(session=session).count()
        context['unique_books_scanned'] = BookScan.objects.filter(
            session=session,
            is_valid=True
        ).values('book').distinct().count()
        context['invalid_scans'] = BookScan.objects.filter(
            session=session,
            is_valid=False
        ).count()
        context['total_books_in_catalog'] = Book.objects.filter(is_active=True).count()
        
        # Progress percentage
        if context['total_books_in_catalog'] > 0:
            context['progress_percentage'] = round(
                (context['unique_books_scanned'] / context['total_books_in_catalog']) * 100,
                2
            )
        else:
            context['progress_percentage'] = 0
        
        return context


class AssignFacultyView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'verification/assign_faculty.html'
    
    def test_func(self):
        return self.request.user.is_office
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session_pk = self.kwargs.get('session_pk')
        context['session'] = get_object_or_404(VerificationSession, pk=session_pk)
        
        # Get available faculty (ordered by joining date - newest first)
        context['available_faculty'] = User.objects.filter(
            role='STAFF',
            is_active=True
        ).exclude(
            assignments__session=context['session'],
            assignments__is_active=True
        ).order_by('joining_date')
        
        # Get already assigned faculty
        context['assigned_faculty'] = FacultyAssignment.objects.filter(
            session=context['session'],
            is_active=True
        ).select_related('faculty')
        
        return context
    
    def post(self, request, *args, **kwargs):
        session_pk = self.kwargs.get('session_pk')
        session = get_object_or_404(VerificationSession, pk=session_pk)
        # Support two modes:
        # 1) Manual selection via faculty_ids[]
        # 2) Auto-assignment: if 'auto_assign' is truthy, assign newest faculty first (default count=30)

        created_count = 0

        try:
            auto_assign = request.POST.get('auto_assign', '').lower() in ['1', 'true', 'yes', 'on']
            assign_count = int(request.POST.get('assign_count', 30))
        except Exception:
            auto_assign = False
            assign_count = 30

        if auto_assign:
            # Select newest joined active verifiers (newest first)
            candidates = User.objects.filter(role='STAFF', is_active_verifier=True).exclude(
                assignments__session=session,
                assignments__is_active=True
            ).order_by('-joining_date')[:assign_count]

            for faculty in candidates:
                if not FacultyAssignment.objects.filter(session=session, faculty=faculty, is_active=True).exists():
                    FacultyAssignment.objects.create(session=session, faculty=faculty, assigned_by=request.user)
                    created_count += 1

            if created_count == 0:
                messages.info(request, 'No eligible faculty found for auto-assignment.')
            else:
                messages.success(request, f'Successfully auto-assigned {created_count} faculty member(s) to the session.')

            return redirect('verification:session_detail', pk=session_pk)

        # Manual assignment flow
        faculty_ids = request.POST.getlist('faculty_ids[]')

        if not faculty_ids:
            messages.error(request, 'Please select at least one faculty member.')
            return redirect('verification:assign_faculty', session_pk=session_pk)

        for faculty_id in faculty_ids:
            faculty = get_object_or_404(User, pk=faculty_id, role='STAFF')

            if not FacultyAssignment.objects.filter(session=session, faculty=faculty, is_active=True).exists():
                FacultyAssignment.objects.create(session=session, faculty=faculty, assigned_by=request.user)
                created_count += 1

        messages.success(request, f'Successfully assigned {created_count} faculty member(s) to verification duty.')
        return redirect('verification:session_detail', pk=session_pk)


class FacultyAssignmentListView(LoginRequiredMixin, ListView):
    model = FacultyAssignment
    template_name = 'verification/assignment_list.html'
    context_object_name = 'assignments'
    paginate_by = 20
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_office or user.is_admin:
            queryset = FacultyAssignment.objects.all()
        else:
            queryset = FacultyAssignment.objects.filter(faculty=user)
        
        # Filter by active assignments
        if self.request.GET.get('active_only') == 'true':
            queryset = queryset.filter(is_active=True)
        
        return queryset.select_related('faculty', 'session').order_by('-assigned_date')


class FacultyAssignmentDetailView(LoginRequiredMixin, DetailView):
    model = FacultyAssignment
    template_name = 'verification/assignment_detail.html'
    context_object_name = 'assignment'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        assignment = self.object
        
        # Get scans for this assignment
        context['scans'] = BookScan.objects.filter(
            assignment=assignment
        ).order_by('-scan_timestamp')[:50]
        
        context['total_scans'] = assignment.scans.count()
        context['valid_scans'] = assignment.scans.filter(is_valid=True).count()
        context['invalid_scans'] = assignment.scans.filter(is_valid=False).count()
        
        return context


class ScannerView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'verification/scanner.html'
    
    def test_func(self):
        return self.request.user.is_staff_member
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get active assignment for this faculty
        try:
            context['assignment'] = FacultyAssignment.objects.filter(
                faculty=self.request.user,
                is_active=True,
                session__status='ACTIVE'
            ).select_related('session').first()
        except FacultyAssignment.DoesNotExist:
            context['assignment'] = None
        
        # Recent scans
        if context['assignment']:
            context['recent_scans'] = BookScan.objects.filter(
                faculty=self.request.user,
                session=context['assignment'].session
            ).order_by('-scan_timestamp')[:10]
        
        return context


@login_required
@require_POST
def scan_book(request):
    """
    AJAX endpoint for scanning books
    """
    if not request.user.is_staff_member:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)
    
    try:
        data = json.loads(request.body)
        scanned_identifier = data.get('identifier', '').strip().lower()
        scan_method = data.get('method', 'MANUAL')

        if not scanned_identifier:
            return JsonResponse({'success': False, 'error': 'No identifier provided'})

        # Try to find the book using case-insensitive accession number
        book = Book.objects.filter(accession_number__iexact=scanned_identifier).first()

        # Get active assignment
        assignment = FacultyAssignment.objects.filter(
            faculty=request.user,
            is_active=True,
            session__status='ACTIVE'
        ).select_related('session').first()
        
        if not assignment:
            return JsonResponse({
                'success': False,
                'error': 'No active verification assignment found'
            })
        
        # Check if already scanned in this session
        existing_scan = BookScan.objects.filter(
            session=assignment.session,
            scanned_identifier=scanned_identifier
        ).first()
        
        if existing_scan:
            return JsonResponse({
                'success': False,
                'error': 'This book has already been scanned in this session',
                'duplicate': True,
                'scanned_by': existing_scan.faculty.get_full_name(),
                'scanned_at': existing_scan.scan_timestamp.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        # Create scan record
        scan = BookScan.objects.create(
            session=assignment.session,
            assignment=assignment,
            faculty=request.user,
            scanned_identifier=scanned_identifier,
            book=book,  # Associate the found book
            is_valid=bool(book),  # Set is_valid based on whether a book was found
            scan_method=scan_method
        )
        
        # Prepare response
        response_data = {
            'success': True,
            'scan_id': scan.id,
            'is_valid': scan.is_valid,
            'scanned_identifier': scan.scanned_identifier,
            'timestamp': scan.scan_timestamp.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        if scan.book:
            response_data['book'] = {
                'accession_number': scan.book.accession_number,
                'title': scan.book.title,
                'authors': scan.book.authors,
                'publisher': scan.book.publisher
            }
        else:
            response_data['error_message'] = 'Book not found in master catalog (Extra Book)'
        
        return JsonResponse(response_data)
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


class ScanLogView(LoginRequiredMixin, ListView):
    model = BookScan
    template_name = 'verification/scan_log.html'
    context_object_name = 'scans'
    paginate_by = 50
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_office or user.is_admin:
            queryset = BookScan.objects.all()
        else:
            queryset = BookScan.objects.filter(faculty=user)
        
        # Filter by session
        session_id = self.request.GET.get('session')
        if session_id:
            queryset = queryset.filter(session_id=session_id)
        
        # Filter by validity
        valid_filter = self.request.GET.get('valid')
        if valid_filter == 'true':
            queryset = queryset.filter(is_valid=True)
        elif valid_filter == 'false':
            queryset = queryset.filter(is_valid=False)
        
        # Search
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(scanned_identifier__icontains=search) |
                Q(book__title__icontains=search) |
                Q(faculty__first_name__icontains=search) |
                Q(faculty__last_name__icontains=search)
            )
        
        return queryset.select_related('faculty', 'book', 'session').order_by('-scan_timestamp')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['sessions'] = VerificationSession.objects.all()
        context['search_query'] = self.request.GET.get('search', '')
        return context


@login_required
@require_POST
def delete_scan(request, pk):
    """
    Delete a scan record (Office only)
    """
    if not request.user.is_office:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)
    
    scan = get_object_or_404(BookScan, pk=pk)
    scan.delete()
    
    messages.success(request, 'Scan record deleted successfully.')
    return JsonResponse({'success': True})


class VerificationAnalysisView(LoginRequiredMixin, TemplateView):
    template_name = 'verification/analysis.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session_pk = self.kwargs.get('session_pk')
        session = get_object_or_404(VerificationSession, pk=session_pk)
        context['session'] = session
        
        # Get all books in catalog
        all_books = set(Book.objects.filter(is_active=True).values_list('accession_number', flat=True))
        
        # Get scanned books
        scanned_books = set(BookScan.objects.filter(
            session=session,
            is_valid=True
        ).values_list('scanned_identifier', flat=True))
        
        # Get extra books (scanned but not in catalog)
        extra_books = BookScan.objects.filter(
            session=session,
            is_valid=False
        ).values_list('scanned_identifier', flat=True).distinct()
        
        # Calculate missing books
        missing_books = all_books - scanned_books
        
        # Statistics
        context['total_books_in_catalog'] = len(all_books)
        context['total_scanned'] = len(scanned_books)
        context['total_missing'] = len(missing_books)
        context['total_extra'] = len(extra_books)
        
        # Percentages
        if context['total_books_in_catalog'] > 0:
            context['scanned_percentage'] = round(
                (context['total_scanned'] / context['total_books_in_catalog']) * 100,
                2
            )
            context['missing_percentage'] = round(
                (context['total_missing'] / context['total_books_in_catalog']) * 100,
                2
            )
        else:
            context['scanned_percentage'] = 0
            context['missing_percentage'] = 0
        
        # Faculty-wise statistics
        context['faculty_stats'] = []
        assignments = FacultyAssignment.objects.filter(session=session)
        for assignment in assignments:
            stats = {
                'faculty': assignment.faculty,
                'scanned_count': assignment.scans.count(),
                'valid_count': assignment.scans.filter(is_valid=True).count(),
                'invalid_count': assignment.scans.filter(is_valid=False).count(),
                'progress_percentage': assignment.progress_percentage
            }
            context['faculty_stats'].append(stats)
        
        return context


class MissingBooksView(LoginRequiredMixin, TemplateView):
    template_name = 'verification/missing_books.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session_pk = self.kwargs.get('session_pk')
        session = get_object_or_404(VerificationSession, pk=session_pk)
        context['session'] = session
        
        # Get all books in catalog
        all_books = Book.objects.filter(is_active=True)
        
        # Get scanned book IDs
        scanned_identifiers = set(BookScan.objects.filter(
            session=session,
            is_valid=True
        ).values_list('scanned_identifier', flat=True))
        
        # Filter missing books
        context['missing_books'] = all_books.exclude(
            accession_number__in=scanned_identifiers
        ).order_by('accession_number')
        
        context['total_missing'] = context['missing_books'].count()
        
        return context


class ExtraBooksView(LoginRequiredMixin, TemplateView):
    template_name = 'verification/extra_books.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session_pk = self.kwargs.get('session_pk')
        session = get_object_or_404(VerificationSession, pk=session_pk)
        context['session'] = session
        
        # Get extra books (scanned but not in catalog)
        context['extra_books'] = BookScan.objects.filter(
            session=session,
            is_valid=False
        ).order_by('-scan_timestamp')
        
        context['total_extra'] = context['extra_books'].count()
        
        return context