from django.urls import path
from . import views

app_name = 'books'

urlpatterns = [
    path('', views.BookListView.as_view(), name='book_list'),
    path('create/', views.BookCreateView.as_view(), name='book_create'),
    path('upload/', views.BookUploadView.as_view(), name='book_upload'),
    path('<int:pk>/', views.BookDetailView.as_view(), name='book_detail'),
    path('<int:pk>/edit/', views.BookUpdateView.as_view(), name='book_edit'),
    path('<int:pk>/delete/', views.BookDeleteView.as_view(), name='book_delete'),
    path('export/', views.export_books, name='book_export'),
    path('uploads/', views.BookUploadHistoryView.as_view(), name='upload_history'),
    path('upload/preview/', views.upload_preview, name='upload_preview'),
]