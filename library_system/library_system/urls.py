from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from accounts import views as accounts_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RedirectView.as_view(url='/dashboard/', permanent=False), name='home'),
    path('accounts/', include('accounts.urls')),
    path('dashboard/', accounts_views.DashboardView.as_view(), name='dashboard'),  # Dashboard routes
    path('books/', include('books.urls')),
    path('verification/', include('verification.urls')),
    path('reports/', include('reports.urls')),
    path('notifications/', include('notifications.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Customize admin site
admin.site.site_header = "Library Verification System"
admin.site.site_title = "Library Admin"
admin.site.index_title = "System Administration"