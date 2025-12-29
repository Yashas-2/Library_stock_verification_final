from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, DetailView, CreateView, UpdateView, TemplateView
from django.contrib import messages
from django.urls import reverse_lazy
from django.db.models import Count, Q
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.conf import settings

from .models import VerificationSession, FacultyAssignment, BookScan
from books.models import Book
from reports.models import Report
from accounts.models import User
from notifications.models import Notification
from reports.utils import generate_excel_report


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
        response = super().form_valid(form)
        messages.success(self.request, 'Verification session created successfully.')
        return response


class VerificationSessionDetailView(LoginRequiredMixin, DetailView):
    model = VerificationSession
    template_name = 'verification/session_detail.html'
    context_object_name = 'session'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session = self.object
        
        # Get scan statistics (count distinct scanned identifiers to avoid duplicates)
        context['total_scans'] = BookScan.objects.filter(session=session).values('scanned_identifier').distinct().count()
        context['valid_scans'] = BookScan.objects.filter(session=session, is_valid=True).values('scanned_identifier').distinct().count()
        context['invalid_scans'] = BookScan.objects.filter(session=session, is_valid=False).values('scanned_identifier').distinct().count()
        
        # Get faculty assignments
        context['assignments'] = FacultyAssignment.objects.filter(session=session).select_related('faculty')
        
        # Get existing reports for this session
        context['session_reports'] = Report.objects.filter(session=session).order_by('-generated_at')
        
        # Calculate progress
        total_books = Book.objects.filter(is_active=True).count()
        if total_books > 0:
            context['progress_percentage'] = round((context['valid_scans'] / total_books) * 100, 2)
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
        ).order_by('-joining_date')
        
        # Get already assigned faculty
        context['assigned_faculty'] = FacultyAssignment.objects.filter(
            session=context['session'],
            is_active=True
        ).select_related('faculty')
        
        return context
    
    def post(self, request, *args, **kwargs):
        session_pk = self.kwargs.get('session_pk')
        session = get_object_or_404(VerificationSession, pk=session_pk)
        
        # Check if this is an auto-assign request
        if request.POST.get('auto_assign') == 'true':
            num_to_assign = int(request.POST.get('assign_count', 30))
            
            # Get already assigned faculty IDs
            already_assigned_ids = FacultyAssignment.objects.filter(
                session=session, is_active=True
            ).values_list('faculty_id', flat=True)
            
            # Get available faculty ordered by joining_date (newest first)
            available_faculty = User.objects.filter(
                role='STAFF',
                is_active=True
            ).exclude(id__in=already_assigned_ids).order_by('-joining_date')[:num_to_assign]
            
            assigned_count = 0
            for faculty in available_faculty:
                if not FacultyAssignment.objects.filter(session=session, faculty=faculty, is_active=True).exists():
                    FacultyAssignment.objects.create(session=session, faculty=faculty, assigned_by=request.user)
                    # Create notification for faculty
                    Notification.objects.create(
                        recipient=faculty,
                        message=f'You have been assigned to verification session: {session.name}',
                        link=f'/verification/scanner/'
                    )
                    assigned_count += 1
            
            if assigned_count > 0:
                messages.success(request, f'Successfully auto-assigned {assigned_count} faculty members.')
            else:
                messages.warning(request, 'No faculty available to assign.')
            
            return redirect('verification:session_detail', pk=session_pk)
        
        # Otherwise, handle manual assignment
        faculty_ids = request.POST.getlist('faculty_ids[]')
        
        if not faculty_ids:
            messages.error(request, 'Please select at least one faculty member.')
            return redirect('verification:assign_faculty', session_pk=session_pk)
        
        for faculty_id in faculty_ids:
            faculty = get_object_or_404(User, pk=faculty_id, role='STAFF')
            
            if not FacultyAssignment.objects.filter(session=session, faculty=faculty, is_active=True).exists():
                FacultyAssignment.objects.create(session=session, faculty=faculty, assigned_by=request.user)
                # Create notification for faculty
                Notification.objects.create(
                    recipient=faculty,
                    message=f'You have been assigned to verification session: {session.name}',
                    link=f'/verification/scanner/'
                )
        
        messages.success(request, 'Faculty members assigned successfully.')
        return redirect('verification:session_detail', pk=session_pk)


class FacultyAssignmentListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = FacultyAssignment
    template_name = 'verification/assignment_list.html'
    context_object_name = 'assignments'
    paginate_by = 20
    
    def test_func(self):
        return self.request.user.is_office or self.request.user.is_admin
    
    def get_queryset(self):
        queryset = FacultyAssignment.objects.filter(is_active=True).select_related('session', 'faculty')
        
        # Filter by session
        session_id = self.request.GET.get('session', '')
        if session_id:
            queryset = queryset.filter(session_id=session_id)
        
        # Filter by faculty
        faculty_id = self.request.GET.get('faculty', '')
        if faculty_id:
            queryset = queryset.filter(faculty_id=faculty_id)
        
        return queryset.order_by('-assigned_date')


class FacultyAssignmentDetailView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    model = FacultyAssignment
    template_name = 'verification/assignment_detail.html'
    context_object_name = 'assignment'
    
    def test_func(self):
        return self.request.user.is_office or self.request.user.is_admin


class ScannerView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'verification/scanner.html'
    
    def test_func(self):
        return self.request.user.role == 'STAFF'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get active assignments for this faculty member
        active_assignments = FacultyAssignment.objects.filter(
            faculty=self.request.user,
            is_active=True
        ).select_related('session')
        
        context['active_assignments'] = active_assignments
        
        # Set default assignment (most recent or from query parameter)
        assignment = None
        
        # Try to get from query parameter first
        session_id = self.request.GET.get('session')
        if session_id:
            try:
                session = VerificationSession.objects.get(pk=session_id, status='ACTIVE')
                assignment = active_assignments.filter(session=session).first()
            except VerificationSession.DoesNotExist:
                pass
        
        # If no assignment from query param, get the first/most recent
        if not assignment and active_assignments.exists():
            assignment = active_assignments.first()
        
        context['assignment'] = assignment
        
        return context


@login_required
def scan_book(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method'})
    
    if request.user.role != 'STAFF':
        return JsonResponse({'success': False, 'error': 'Unauthorized'})
    
    try:
        scanned_id = request.POST.get('identifier', '').strip()
        session_id = request.POST.get('session_id')
        method = request.POST.get('method', 'MANUAL')
        
        if not scanned_id:
            return JsonResponse({'success': False, 'error': 'No identifier provided'})
        
        if not session_id:
            return JsonResponse({'success': False, 'error': 'No session selected'})
        
        # Get session and assignment
        session = get_object_or_404(VerificationSession, pk=session_id, status='ACTIVE')
        assignment = get_object_or_404(FacultyAssignment, session=session, faculty=request.user, is_active=True)
        
        # Create book scan record
        scan = BookScan.objects.create(
            session=session,
            assignment=assignment,
            faculty=request.user,
            scanned_identifier=scanned_id,
            scan_method=method
        )
        
        # Return scan details
        return JsonResponse({
            'success': True,
            'scan_id': scan.id,
            'identifier': scan.scanned_identifier,
            'is_valid': scan.is_valid,
            'title': scan.book.title if scan.book else '',
            'authors': scan.book.authors if scan.book else '',
            'message': 'Valid book' if scan.is_valid else 'Not found in catalog'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
def upload_excel_scan(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method'})
    
    if request.user.role != 'STAFF':
        return JsonResponse({'success': False, 'error': 'Unauthorized'})
    
    try:
        excel_file = request.FILES.get('excel_file')
        if not excel_file:
            return JsonResponse({'success': False, 'error': 'No file provided'})

        assignment = FacultyAssignment.objects.filter(
            faculty=request.user, is_active=True
        ).select_related('session').first()
        
        if not assignment:
            return JsonResponse({'success': False, 'error': 'You do not have an active session assignment'})
        
        session = assignment.session
        
        # --- Multi-Stage Deduplication Logic ---
        try:
            import pandas as pd
        except ImportError:
            return JsonResponse({'success': False, 'error': 'pandas is required for Excel upload. Please install pandas in the environment.'})

        # Read the Excel file, assuming the first row is the header.
        # If no header is present, pandas may create numeric column names (0,1,..).
        # We defensively convert all column names to strings before lowercasing.
        df = pd.read_excel(excel_file)

        # Try to find a column that looks like an accession number. 
        # Common names: 'accession_number', 'Accession Number', 'ID', 'Code', etc.
        # Default to the first column if no clear header is found.
        possible_header_names = ['accession_number', 'accession_no', 'accession', 'id', 'code', 'book_id']
        accession_column = None
        
        # Convert column names to lowercase for case-insensitive matching
        # Use a safe conversion in case column names are non-string (e.g., RangeIndex)
        df.columns = [str(c).lower() for c in df.columns]

        for col_name in possible_header_names:
            if col_name in df.columns:
                accession_column = col_name
                break
        
        # If no specific header found, assume the first column is data
        if accession_column is None and not df.empty:
            accession_column = df.columns[0] # Use the actual first column name (which could be 0 if header=None was used originally)
        
        if accession_column is None:
            # This case means the file is empty or has no recognizable columns
            return JsonResponse({'success': True, 'processed': 0, 'message': 'The uploaded file is empty or contains no recognizable data columns.'})

        # Extract accession numbers from the identified column
        accession_numbers_from_file = [
            str(item).strip() 
            for item in df[accession_column].dropna().tolist() 
            if str(item).strip() and str(item).strip().lower() != 'nan'
        ]
        
        if not accession_numbers_from_file:
            return JsonResponse({'success': True, 'processed': 0, 'message': 'The uploaded file is empty or contains no valid accession numbers.'})

        # 2. Remove duplicates within the uploaded file.
        unique_accession_numbers_in_file = set(accession_numbers_from_file)
        
        # 3. Find which of these are already in the database for this session.
        existing_scans_in_db = set(BookScan.objects.filter(
            session=session, 
            scanned_identifier__in=unique_accession_numbers_in_file
        ).values_list('scanned_identifier', flat=True))
        
        # 4. Determine the final list of new scans to insert.
        new_scans_to_insert = list(unique_accession_numbers_in_file - existing_scans_in_db)
        
        duplicate_count = len(accession_numbers_from_file) - len(new_scans_to_insert)

        if not new_scans_to_insert:
            return JsonResponse({'success': True, 'processed': 0, 'duplicate_count': duplicate_count, 'message': 'No new books to scan. All entries were duplicates.'})
        
        # --- Bulk Create and Update ---
        scan_objects = [
            BookScan(
                session=session,
                assignment=assignment,
                faculty=request.user,
                scanned_identifier=scanned_id,
                scan_method='EXCEL_UPLOAD'
            ) for scanned_id in new_scans_to_insert
        ]
        created_scans = BookScan.objects.bulk_create(scan_objects, batch_size=1000)
        
        # In-Memory Validation
        books_in_catalog = Book.objects.filter(
            accession_number__in=new_scans_to_insert,
            is_active=True
        ).values('accession_number', 'id')
        
        book_map = {book['accession_number']: book['id'] for book in books_in_catalog}
        
        success_count = 0
        error_count = 0
        
        for scan in created_scans:
            book_id = book_map.get(scan.scanned_identifier)
            if book_id:
                scan.book_id = book_id
                scan.is_valid = True
                success_count += 1
            else:
                scan.is_valid = False
                error_count += 1
        
        BookScan.objects.bulk_update(created_scans, ['book_id', 'is_valid'], batch_size=1000)
        
        return JsonResponse({
            'success': True,
            'processed': len(created_scans),
            'success_count': success_count,
            'duplicate_count': duplicate_count,
            'error_count': error_count,
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': str(e)})


class ScanLogView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = BookScan
    template_name = 'verification/scan_log.html'
    context_object_name = 'scans'
    paginate_by = 50
    
    def test_func(self):
        return self.request.user.is_office or self.request.user.is_admin or self.request.user.role == 'STAFF'
    
    def get_queryset(self):
        queryset = BookScan.objects.all().select_related('session', 'assignment', 'faculty', 'book')
        
        # Filter by session
        session_id = self.request.GET.get('session', '')
        if session_id:
            queryset = queryset.filter(session_id=session_id)
        
        # Filter by faculty
        faculty_id = self.request.GET.get('faculty', '')
        if faculty_id:
            queryset = queryset.filter(faculty_id=faculty_id)
        
        # Filter by validity
        validity = self.request.GET.get('validity', '')
        if validity == 'valid':
            queryset = queryset.filter(is_valid=True)
        elif validity == 'invalid':
            queryset = queryset.filter(is_valid=False)
        
        return queryset.order_by('-scan_timestamp')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Get sessions and faculty for filters
        context['sessions'] = VerificationSession.objects.all().order_by('-start_date')
        context['faculty'] = User.objects.filter(role='STAFF').order_by('username')
        return context


@login_required
@require_POST
def delete_scan(request, pk):
    if request.user.role != 'STAFF' and not request.user.is_office:
        return JsonResponse({'success': False, 'error': 'Unauthorized'})
    
    try:
        scan = get_object_or_404(BookScan, pk=pk)
        
        # Check permissions
        if request.user.role == 'STAFF' and scan.faculty != request.user:
            return JsonResponse({'success': False, 'error': 'Cannot delete scans created by other faculty'})
        
        scan.delete()
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


class VerificationAnalysisView(LoginRequiredMixin, TemplateView):
    template_name = 'verification/analysis.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session_pk = self.kwargs.get('session_pk')
        session = get_object_or_404(VerificationSession, pk=session_pk)
        context['session'] = session
        
        # Get all books in catalog
        all_books = set(Book.objects.filter(is_active=True).values_list('accession_number', flat=True))
        
        # Get scanned books - use scanned_identifier (not book__accession_number) because bulk_create bypasses save()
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
        ).values_list('book__accession_number', flat=True))
        
        # Filter missing books
        context['missing_books'] = all_books.exclude(
            accession_number__in=scanned_identifiers
        ).order_by('accession_number')
        
        context['total_extra'] = context['extra_books'].count()
        
        return context


@login_required
def delete_session(request, pk):
    """
    Delete a verification session (office users only).
    Cascades to delete related FacultyAssignment and BookScan records.
    """
    session = get_object_or_404(VerificationSession, pk=pk)
    
    # Access control: only office users can delete sessions
    if not request.user.is_office:
        messages.error(request, 'You do not have permission to delete sessions.')
        return redirect('verification:session_detail', pk=pk)
    
    # Store session name for the success message
    session_name = session.name
    
    # Delete related data (cascading):
    # - FacultyAssignment.objects.filter(session=session) will be deleted
    # - BookScan.objects.filter(session=session) will be deleted
    # - Report.objects.filter(session=session) will be deleted
    session.delete()
    
    messages.success(request, f'Session "{session_name}" and all its related data (assignments, scans, reports) have been deleted successfully.')
    return redirect('verification:session_list')

class DownloadMissingBooksView(LoginRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        session_pk = self.kwargs.get('session_pk')
        session = get_object_or_404(VerificationSession, pk=session_pk)
        
        # Get all books in catalog
        all_books = Book.objects.filter(is_active=True)
        
        # Get scanned book IDs
        scanned_identifiers = set(BookScan.objects.filter(
            session=session,
            is_valid=True
        ).values_list('book__accession_number', flat=True))
        
        # Filter missing books
        missing_books = all_books.exclude(
            accession_number__in=scanned_identifiers
        ).order_by('accession_number')
        
        # Prepare data for Excel
        data = {
            'Accession Number': [book.accession_number for book in missing_books],
            'Title': [book.title for book in missing_books],
            'Authors': [book.authors for book in missing_books],
            'Publisher': [book.publisher for book in missing_books],
            'Year': [book.year_of_publication for book in missing_books],
        }
        
        # Generate Excel report
        report_bytes = generate_excel_report(
            data=data,
            title=f"Missing Books Report - {session.name}",
            meta={
                "Generated By": request.user.get_full_name(),
                "Generation Date": timezone.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Total Missing Books": missing_books.count()
            }
        )
        
        # Return response
        response = HttpResponse(
            report_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="missing_books_{session.name}.xlsx"'
        return response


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