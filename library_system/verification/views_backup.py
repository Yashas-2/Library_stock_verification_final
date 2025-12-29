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


class VerificationSessionDetailView(LoginRequiredMixin, DetailView):
    model = VerificationSession
    template_name = 'verification/session_detail.html'
    context_object_name = 'session'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session = self.object
        
        # Get scan statistics
        context['total_scans'] = BookScan.objects.filter(session=session).count()
        context['valid_scans'] = BookScan.objects.filter(session=session, is_valid=True).count()
        context['invalid_scans'] = BookScan.objects.filter(session=session, is_valid=False).count()
        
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