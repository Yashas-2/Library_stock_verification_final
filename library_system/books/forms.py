from django import forms
from .models import Book, BookUpload


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            'accession_number', 'title', 'authors', 'publisher',
            'year_of_publication', 'isbn', 'edition', 'pages',
            'price', 'location', 'is_active'
        ]
        widgets = {
            'accession_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter accession number'
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter book title'
            }),
            'authors': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter author names'
            }),
            'publisher': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter publisher'
            }),
            'year_of_publication': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'YYYY'
            }),
            'isbn': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter ISBN'
            }),
            'edition': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter edition'
            }),
            'pages': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Number of pages'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00'
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Shelf location'
            }),
        }


class BookUploadForm(forms.ModelForm):
    class Meta:
        model = BookUpload
        fields = ['file', 'notes']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.xlsx,.xls,.csv,.json,.xml'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional notes about this upload'
            }),
        }