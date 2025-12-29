from django.contrib import admin
from .models import Book, BookUpload

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['accession_number', 'title', 'authors', 'publisher', 'year_of_publication', 'is_active']
    list_filter = ['is_active', 'year_of_publication', 'publisher']
    search_fields = ['accession_number', 'title', 'authors', 'isbn']
    list_per_page = 50
    
    fieldsets = (
        ('Book Information', {
            'fields': ('accession_number', 'title', 'authors')
        }),
        ('Publication Details', {
            'fields': ('publisher', 'year_of_publication', 'isbn', 'edition', 'pages')
        }),
        ('Additional Info', {
            'fields': ('price', 'location', 'is_active')
        }),
    )

@admin.register(BookUpload)
class BookUploadAdmin(admin.ModelAdmin):
    list_display = ['uploaded_by', 'upload_date', 'total_records', 'successful_imports', 'failed_imports']
    list_filter = ['upload_date']
    search_fields = ['uploaded_by__username']
    date_hierarchy = 'upload_date'
    readonly_fields = ['upload_date', 'total_records', 'successful_imports', 'failed_imports']