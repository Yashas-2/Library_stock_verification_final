from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, DetailView, CreateView
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Report, ReportAttachment
from .utils import generate_report_excel, generate_excel_report  # full and simple generators
from verification.models import VerificationSession, FacultyAssignment, BookScan
from books.models import Book


class ReportListView(LoginRequiredMixin, ListView):
    model = Report
    template_name = 'reports/report_list.html'
    context_object_name = 'reports'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Report.objects.all()
        
        # Filter by status
        status = self.request.GET.get('status', '')
        if status:
            queryset = queryset.filter(status=status)
        
        # Filter by report type
        report_type = self.request.GET.get('type', '')
        if report_type:
            queryset = queryset.filter(report_type=report_type)
        
        # Filter by session
        session_id = self.request.GET.get('session', '')
        if session_id:
            queryset = queryset.filter(session_id=session_id)
        
        # Access control
        if self.request.user.is_staff_member:
            # Staff can only see approved reports
            queryset = queryset.filter(status='APPROVED')
        
        return queryset.select_related('session', 'generated_by').order_by('-generated_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Get all sessions for the filter dropdown
        context['all_sessions'] = VerificationSession.objects.all().order_by('-start_date')
        return context


class ReportDetailView(LoginRequiredMixin, DetailView):
    model = Report
    template_name = 'reports/report_detail.html'
    context_object_name = 'report'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        report = self.object
        
        # Get session details
        session = report.session
        context['session'] = session
        
        # Get faculty assignments
        context['assignments'] = FacultyAssignment.objects.filter(
            session=session
        ).select_related('faculty')
        
        # Get attachments
        context['attachments'] = report.attachments.all()
        
        return context


class GenerateReportView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Report
    template_name = 'reports/generate_report.html'
    fields = ['report_type', 'title']
    
    def test_func(self):
        return self.request.user.is_office
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session_pk = self.kwargs.get('session_pk')
        context['session'] = get_object_or_404(VerificationSession, pk=session_pk)
        return context
    
    def form_valid(self, form):
        session_pk = self.kwargs.get('session_pk')
        session = get_object_or_404(VerificationSession, pk=session_pk)
        
        form.instance.session = session
        form.instance.generated_by = self.request.user
        form.instance.status = 'DRAFT'
        
        # Calculate statistics using the same logic as in Excel generation
        # Get all active books in catalog
        all_books = set(Book.objects.filter(is_active=True).values_list('accession_number', flat=True))
        
        # Get scanned identifiers for valid (matching) books
        scanned_identifiers = set(BookScan.objects.filter(
            session=session,
            is_valid=True
        ).values_list('book__accession_number', flat=True))
        
        # Get extra books (scanned but not in catalog)
        extra_books_count = BookScan.objects.filter(
            session=session,
            is_valid=False
        ).values('scanned_identifier').distinct().count()
        
        # Calculate missing books (in catalog but not scanned)
        missing_accession_numbers = all_books - scanned_identifiers
        missing_books_count = len(missing_accession_numbers)
        
        # Calculate scanned books count (valid matches)
        scanned_books_count = len(scanned_identifiers)
        
        form.instance.total_books_in_catalog = len(all_books)
        form.instance.total_books_scanned = scanned_books_count
        form.instance.total_extra_books = extra_books_count
        form.instance.total_missing_books = missing_books_count
        
        report = form.save()
        
        # Generate Excel file only
        try:
            excel_path = generate_report_excel(report)

            if excel_path:
                # Ensure the file is stored through Django storage so FileField works correctly
                from django.core.files import File
                from django.conf import settings
                abs_path = os.path.join(settings.MEDIA_ROOT, excel_path)
                if os.path.exists(abs_path):
                    with open(abs_path, 'rb') as f:
                        django_file = File(f)
                        # Use the original filename when saving to the FileField
                        report.excel_file.save(os.path.basename(abs_path), django_file, save=False)

            report.save()

            messages.success(self.request, 'Excel report generated successfully.')
        except Exception as e:
            messages.error(self.request, f'Error generating Excel report: {str(e)}')
        
        return redirect('reports:report_detail', pk=report.pk)


class AddAttachmentView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = ReportAttachment
    template_name = 'reports/add_attachment.html'
    fields = ['title', 'file']
    
    def test_func(self):
        return self.request.user.is_office
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        report_pk = self.kwargs.get('pk')
        context['report'] = get_object_or_404(Report, pk=report_pk)
        return context
    
    def form_valid(self, form):
        report_pk = self.kwargs.get('pk')
        report = get_object_or_404(Report, pk=report_pk)
        
        form.instance.report = report
        form.instance.uploaded_by = self.request.user
        
        messages.success(self.request, 'Attachment added successfully.')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('reports:report_detail', kwargs={'pk': self.kwargs.get('pk')})


@login_required
@require_POST
def approve_report(request, pk):
    """
    Admin approves a report
    """
    if not request.user.is_admin:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)
    
    report = get_object_or_404(Report, pk=pk)
    
    if report.status != 'PENDING_APPROVAL':
        return JsonResponse({
            'success': False,
            'error': 'Only pending reports can be approved'
        })
    
    report.status = 'APPROVED'
    report.reviewed_by = request.user
    report.reviewed_at = timezone.now()
    report.save()
    
    messages.success(request, 'Report approved successfully.')
    return JsonResponse({'success': True})


@login_required
@require_POST
def reject_report(request, pk):
    """
    Admin rejects a report
    """
    if not request.user.is_admin:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)
    
    report = get_object_or_404(Report, pk=pk)
    
    if report.status != 'PENDING_APPROVAL':
        return JsonResponse({
            'success': False,
            'error': 'Only pending reports can be rejected'
        })
    
    review_notes = request.POST.get('notes', '')
    
    report.status = 'REJECTED'
    report.reviewed_by = request.user
    report.reviewed_at = timezone.now()
    report.review_notes = review_notes
    report.save()
    
    messages.success(request, 'Report rejected.')
    return JsonResponse({'success': True})


@login_required
def download_pdf(request, pk):
    """
    Download report as PDF
    """
    report = get_object_or_404(Report, pk=pk)
    
    # Access control
    if request.user.is_staff_member and report.status != 'APPROVED':
        messages.error(request, 'You can only download approved reports.')
        return redirect('reports:report_list')
    
    # PDF files are no longer generated
    messages.error(request, 'PDF reports are no longer available. Please download the Excel version.')
    return redirect('reports:report_detail', pk=pk)


@login_required
def delete_report(request, pk):
    """
    Delete a report (office users only)
    """
    report = get_object_or_404(Report, pk=pk)
    
    # Access control: only office users can delete
    if not request.user.is_office:
        messages.error(request, 'You do not have permission to delete reports.')
        return redirect('reports:report_detail', pk=pk)
    
    # Delete the report (cascades to attachments automatically)
    report_title = report.title
    session_pk = report.session.pk
    report.delete()
    
    messages.success(request, f'Report "{report_title}" deleted successfully.')
    return redirect('reports:report_list')


@login_required
def download_excel(request, pk):
    """
    Download report as Excel
    """
    report = get_object_or_404(Report, pk=pk)
    
    # Access control: Allow report creator or admin to download regardless of status
    # Allow staff members to download only approved reports
    if not (request.user == report.generated_by or request.user.is_admin):
        if request.user.is_staff_member and report.status != 'APPROVED':
            messages.error(request, 'You can only download approved reports.')
            return redirect('reports:report_list')
        elif not request.user.is_staff_member:
            # Regular users can only download their own reports
            if request.user != report.generated_by:
                messages.error(request, 'You do not have permission to download this report.')
                return redirect('reports:report_list')
    
    # If the Excel file isn't yet generated, try to generate it on-the-fly and attach it
    if not report.excel_file:
        # Try the full generator first; if it fails, fall back to the simple bytes generator
        excel_path = None
        try:
            excel_path = generate_report_excel(report)
        except Exception as e:
            import traceback
            traceback.print_exc()
            excel_path = None

        if excel_path:
            from django.conf import settings
            from django.core.files import File
            import os

            abs_path = os.path.join(settings.MEDIA_ROOT, excel_path)
            if os.path.exists(abs_path):
                with open(abs_path, 'rb') as f:
                    django_file = File(f)
                    report.excel_file.save(os.path.basename(abs_path), django_file, save=True)
            else:
                # If the full generator returned a path but the file is missing, clear excel_path to trigger fallback
                excel_path = None

        if not excel_path:
            # Fallback: create a simple Excel in-memory with key stats and save it
            try:
                # Compute basic stats similar to GenerateReportView
                all_books = set(Book.objects.filter(is_active=True).values_list('accession_number', flat=True))
                scanned_identifiers = set(BookScan.objects.filter(
                    session=report.session,
                    is_valid=True
                ).values_list('book__accession_number', flat=True))

                extra_books_count = BookScan.objects.filter(
                    session=report.session,
                    is_valid=False
                ).values('scanned_identifier').distinct().count()

                missing_accession_numbers = all_books - scanned_identifiers
                missing_books_count = len(missing_accession_numbers)
                scanned_books_count = len(scanned_identifiers)

                meta = {
                    'Session': getattr(report.session, 'name', ''),
                    'Generated By': report.generated_by.get_full_name() if report.generated_by else ''
                }

                data = {
                    'Metric': ['Total Books in Catalog', 'Books Scanned', 'Missing Books', 'Extra Books'],
                    'Value': [str(len(all_books)), str(scanned_books_count), str(missing_books_count), str(extra_books_count)]
                }

                excel_bytes = generate_excel_report(data, title=f'Report_{report.id}', meta=meta)
                if not excel_bytes:
                    messages.error(request, 'Could not generate Excel report at this time.')
                    return redirect('reports:report_detail', pk=pk)

                # Save bytes to FileField
                from django.core.files.base import ContentFile
                filename = f'report_{report.id}_{getattr(report.session, "name", "session")}.xlsx'
                report.excel_file.save(filename, ContentFile(excel_bytes), save=True)

            except Exception as e:
                import traceback
                traceback.print_exc()
                messages.error(request, f'Error generating Excel report: {e}')
                return redirect('reports:report_detail', pk=pk)

    # Stream the stored file
    try:
        response = HttpResponse(
            report.excel_file.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        filename = f"report_{report.id}_{report.session.name}.xlsx"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
    except Exception as e:
        messages.error(request, f'Error serving Excel file: {e}')
        return redirect('reports:report_detail', pk=pk)