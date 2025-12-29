from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Sum, Q
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from django.conf import settings

import pandas as pd
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
import csv
import json
import xml.etree.ElementTree as ET
import os
from django.core.files.storage import default_storage
from datetime import datetime

from .models import Book, BookUpload
from .forms import BookUploadForm, BookForm


class BookListView(LoginRequiredMixin, ListView):
    model = Book
    template_name = 'books/book_list.html'
    context_object_name = 'books'
    paginate_by = 50
    
    def get_queryset(self):
        queryset = Book.objects.filter(is_active=True)
        
        # Search functionality
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(accession_number__icontains=search) |
                Q(title__icontains=search) |
                Q(authors__icontains=search) |
                Q(isbn__icontains=search) |
                Q(publisher__icontains=search)
            )
        
        # Sort
        sort_by = self.request.GET.get('sort', 'accession_number')
        if sort_by in ['accession_number', 'title', 'authors', 'year_of_publication']:
            queryset = queryset.order_by(sort_by)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('search', '')
        context['total_books'] = Book.objects.filter(is_active=True).count()
        return context


class BookDetailView(LoginRequiredMixin, DetailView):
    model = Book
    template_name = 'books/book_detail.html'
    context_object_name = 'book'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Show scan history for this book
        context['scan_history'] = self.object.scans.all()[:10]
        return context


class BookUploadView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = BookUpload
    form_class = BookUploadForm
    template_name = 'books/book_upload.html'
    success_url = reverse_lazy('books:book_list')
    
    def test_func(self):
        return self.request.user.is_office
    
    def post(self, request, *args, **kwargs):
        form = self.get_form()
        if form.is_valid():
            uploaded_file = form.cleaned_data['file']
            
            # Save the uploaded file temporarily
            temp_file_path = default_storage.save(uploaded_file.name, uploaded_file)
            full_temp_file_path = os.path.join(default_storage.location, temp_file_path)
            
            # Create BookUpload record
            book_upload = form.save(commit=False)
            book_upload.uploaded_by = request.user
            book_upload.file = uploaded_file # Associate the uploaded file
            book_upload.save()

            # Process the file

            # Process the file
            headers, data, successful_imports, failed_imports, errors, total_records = process_book_file(full_temp_file_path, request.user, preview_only=False)

            # Update BookUpload record
            book_upload.successful_imports = successful_imports
            book_upload.failed_imports = failed_imports
            book_upload.notes = json.dumps(errors) if errors else 'All records imported successfully'
            book_upload.total_records = total_records
            book_upload.save()

            # Store results in session for display on history page
            request.session['latest_upload_results'] = {
                'upload_id': book_upload.id,
                'successful_imports': successful_imports,
                'failed_imports': failed_imports,
                'total_records': total_records,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'errors': errors[:10], # Limit errors shown in session
            }

            if failed_imports > 0:
                messages.error(request, f"Successfully processed {successful_imports} books, but encountered {failed_imports} errors.")
                for error in errors[:5]:
                    messages.error(request, error)
            else:
                messages.success(request, f"Successfully uploaded and processed {successful_imports} books.")
            return redirect('books:upload_history')
        else:
            return self.form_invalid(form)
    
def process_book_file(file_path, user, preview_only=False):
    headers = []
    data = []
    successful_imports = 0
    failed_imports = 0
    errors = []
    total_records = 0

    try:
        file_extension = os.path.splitext(file_path)[1].lower()

        if file_extension in ['.xlsx', '.xls']:
            # Try to detect if there are header metadata rows (college name, etc.)
            df_check = pd.read_excel(file_path, header=None, nrows=10)
            
            # Look for a row where the first column is "Accn No" (the actual header)
            header_row = None
            for idx, row in df_check.iterrows():
                first_val = str(row.iloc[0]).strip().lower() if pd.notna(row.iloc[0]) else ''
                if first_val == 'accn no':
                    header_row = idx
                    break
            
            # If we found a custom header row, use it; otherwise use default
            if header_row is not None and header_row > 0:
                df = pd.read_excel(file_path, header=header_row)
            else:
                df = pd.read_excel(file_path)
        elif file_extension == '.csv':
            df = pd.read_csv(file_path)
        elif file_extension == '.json':
            with open(file_path, 'r', encoding='utf-8') as f:
                json_data = json.load(f)
            if not isinstance(json_data, list):
                raise ValueError("JSON file must contain a list of book objects.")
            df = pd.DataFrame(json_data)
        elif file_extension == '.xml':
            tree = ET.parse(file_path)
            root = tree.getroot()
            xml_data = []
            for book_elem in root.findall('Book'):
                book_dict = {}
                for child in book_elem:
                    book_dict[child.tag] = child.text
                xml_data.append(book_dict)
            df = pd.DataFrame(xml_data)
        else:
            raise ValueError("Unsupported file format.")

        df = df.where(pd.notna(df), None)  # Replace NaN with None

        if df.empty:
            raise ValueError("File is empty or contains no data.")

        headers = df.columns.tolist()
        data = df.to_dict(orient='records')
        total_records = len(data)

        if preview_only:
            return headers, data, successful_imports, failed_imports

        for row_num, row_data in enumerate(data, start=2):
            # Normalize accession number field name
            accession_number_key = None
            for key in row_data.keys():
                if key.lower() in ['accession number', 'accn no']:
                    accession_number_key = key
                    break
            
            # Normalize title field name
            title_key = None
            for key in row_data.keys():
                if key.lower() == 'title':
                    title_key = key
                    break
            
            accession_number = row_data.get(accession_number_key) if accession_number_key else None
            title = row_data.get(title_key) if title_key else None

            if not accession_number or not title:
                errors.append(f"Row {row_num}: Missing required 'Accession Number' or 'Title'.")
                failed_imports += 1
                continue

            try:
                book, created = Book.objects.update_or_create(
                    accession_number=accession_number,
                    defaults={
                        'title': title,
                        'authors': row_data.get('Authors') or row_data.get('authors') or '',
                        'publisher': row_data.get('Publisher') or row_data.get('publisher') or '',
                        'year_of_publication': row_data.get('Year') or row_data.get('year') or row_data.get('Year of Publication') or row_data.get('year of publication') or '',
                        'isbn': row_data.get('ISBN') or row_data.get('isbn') or '',
                        'edition': row_data.get('Edition') or row_data.get('edition') or '',
                        'pages': row_data.get('Pages') or row_data.get('pages') or '',
                        'price': row_data.get('Price') or row_data.get('price'),
                        'location': row_data.get('Location') or row_data.get('location') or '',
                    }
                )
                successful_imports += 1
            except Exception as e:
                errors.append(f"Row {row_num}: Error importing book '{accession_number}' - {e}")
                failed_imports += 1

    except Exception as e:
        errors.append(f"File processing error: {e}")
        failed_imports = total_records # Mark all as failed if file processing fails

    return headers, data, successful_imports, failed_imports, errors, total_records


class BookCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Book
    form_class = BookForm
    template_name = 'books/book_edit.html'
    
    def test_func(self):
        return self.request.user.is_office
    
    def get_success_url(self):
        return reverse_lazy('books:book_detail', kwargs={'pk': self.object.pk})
    
    def form_valid(self, form):
        messages.success(self.request, 'Book created successfully.')
        return super().form_valid(form)


class BookUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Book
    form_class = BookForm
    template_name = 'books/book_edit.html'
    
    def test_func(self):
        return self.request.user.is_office
    
    def get_success_url(self):
        return reverse_lazy('books:book_detail', kwargs={'pk': self.object.pk})
    
    def form_valid(self, form):
        messages.success(self.request, 'Book updated successfully.')
        return super().form_valid(form)


class BookDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Book
    template_name = 'books/book_confirm_delete.html'
    success_url = reverse_lazy('books:book_list')
    
    def test_func(self):
        return self.request.user.is_office
    
    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        # Soft delete
        self.object.is_active = False
        self.object.save()
        messages.success(request, 'Book deleted successfully.')
        return redirect(self.success_url)


class BookUploadHistoryView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = BookUpload
    template_name = 'books/upload_history.html'
    context_object_name = 'uploads'
    paginate_by = 20
    
    def test_func(self):
        return self.request.user.is_office or self.request.user.is_admin

    def get_queryset(self):
        return super().get_queryset().order_by('id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['latest_upload_results'] = self.request.session.pop('latest_upload_results', None)
        return context



@login_required
@require_POST
def upload_preview(request):
    if 'file' not in request.FILES:
        return JsonResponse({'error': 'No file uploaded.'}, status=400)

    uploaded_file = request.FILES['file']
    temp_file_path = None
    try:
        # Save the uploaded file temporarily
        file_name = default_storage.save(uploaded_file.name, uploaded_file)
        file_path = os.path.join(settings.MEDIA_ROOT, file_name)

        # Process the file in preview mode
        headers, data, _, _ = process_book_file(file_path, request.user, preview_only=True)

        # Limit data to first 10 rows for preview
        preview_data = data[:10]

        return JsonResponse({'headers': headers, 'data': preview_data})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

    finally:
        # Clean up the temporary file
        if 'file_path' in locals() and os.path.exists(file_path):
            os.remove(file_path)


@login_required
def export_books(request):
    """
    Export books to Excel
    """
    # Create workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Books Master Catalog"
    
    # Define headers
    headers = [
        'Accession Number', 'Title', 'Authors', 'Publisher',
        'Year of Publication', 'ISBN', 'Edition', 'Pages', 'Price', 'Location'
    ]
    
    # Style headers
    header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF')
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    # Add data
    books = Book.objects.filter(is_active=True).order_by('accession_number')
    for row_num, book in enumerate(books, 2):
        ws.cell(row=row_num, column=1).value = book.accession_number
        ws.cell(row=row_num, column=2).value = book.title
        ws.cell(row=row_num, column=3).value = book.authors
        ws.cell(row=row_num, column=4).value = book.publisher
        ws.cell(row=row_num, column=5).value = book.year_of_publication
        ws.cell(row=row_num, column=6).value = book.isbn
        ws.cell(row=row_num, column=7).value = book.edition
        ws.cell(row=row_num, column=8).value = book.pages
        ws.cell(row=row_num, column=9).value = float(book.price) if book.price else ''
        ws.cell(row=row_num, column=10).value = book.location
    
    # Auto-size columns
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(cell.value)
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Prepare response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f'books_catalog_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    response['Content-Disposition'] = f'attachment; filename={filename}'
    
    wb.save(response)
    return response