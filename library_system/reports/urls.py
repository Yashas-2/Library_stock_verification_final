from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.ReportListView.as_view(), name='report_list'),
    path('generate/<int:session_pk>/', views.GenerateReportView.as_view(), name='generate_report'),
    path('<int:pk>/', views.ReportDetailView.as_view(), name='report_detail'),
    path('<int:pk>/approve/', views.approve_report, name='approve_report'),
    path('<int:pk>/reject/', views.reject_report, name='reject_report'),
    path('<int:pk>/download-pdf/', views.download_pdf, name='download_pdf'),
    path('<int:pk>/download-excel/', views.download_excel, name='download_excel'),
    path('<int:pk>/delete/', views.delete_report, name='delete_report'),
    path('<int:pk>/add-attachment/', views.AddAttachmentView.as_view(), name='add_attachment'),
]