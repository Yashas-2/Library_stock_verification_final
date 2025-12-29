from django.urls import path
from . import views

app_name = 'verification'

urlpatterns = [
    # Sessions
    path('sessions/', views.VerificationSessionListView.as_view(), name='session_list'),
    path('sessions/create/', views.VerificationSessionCreateView.as_view(), name='session_create'),
    path('sessions/<int:pk>/', views.VerificationSessionDetailView.as_view(), name='session_detail'),
    path('sessions/<int:pk>/delete/', views.delete_session, name='delete_session'),
    
    # Faculty Assignment
    path('sessions/<int:session_pk>/assign-faculty/', views.AssignFacultyView.as_view(), name='assign_faculty'),
    path('assignments/', views.FacultyAssignmentListView.as_view(), name='assignment_list'),
    path('assignments/<int:pk>/', views.FacultyAssignmentDetailView.as_view(), name='assignment_detail'),
    
    # Scanning
    path('scanner/', views.ScannerView.as_view(), name='scanner'),
    path('scan/', views.scan_book, name='scan_book'),
    path('upload-excel/', views.upload_excel_scan, name='upload_excel'),
    path('scans/', views.ScanLogView.as_view(), name='scan_log'),
    path('scans/<int:pk>/delete/', views.delete_scan, name='delete_scan'),
    
    # Verification Analysis
    path('analysis/<int:session_pk>/', views.VerificationAnalysisView.as_view(), name='analysis'),
    path('missing-books/<int:session_pk>/', views.MissingBooksView.as_view(), name='missing_books'),
    path('missing-books/<int:session_pk>/download/', views.DownloadMissingBooksView.as_view(), name='download_missing'),
    path('extra-books/<int:session_pk>/', views.ExtraBooksView.as_view(), name='extra_books'),
]