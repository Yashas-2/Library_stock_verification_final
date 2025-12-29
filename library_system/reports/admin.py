from django.contrib import admin
from .models import Report, ReportAttachment

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ['title', 'report_type', 'status', 'generated_by', 'generated_at', 'reviewed_by']
    list_filter = ['status', 'report_type', 'generated_at']
    search_fields = ['title', 'generated_by__username']
    date_hierarchy = 'generated_at'
    readonly_fields = ['generated_at', 'reviewed_at']

@admin.register(ReportAttachment)
class ReportAttachmentAdmin(admin.ModelAdmin):
    list_display = ['title', 'report', 'uploaded_by', 'uploaded_at']
    list_filter = ['uploaded_at']
    search_fields = ['title', 'report__title']
    date_hierarchy = 'uploaded_at'