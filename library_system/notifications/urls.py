from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    path('get_notifications/', views.get_notifications, name='get_notifications'),
    path('mark_as_read/', views.mark_as_read, name='mark_as_read'),
    path('mark_all_as_read/', views.mark_all_as_read, name='mark_all_as_read'),
    path('all/', views.notification_list, name='notification_list'),
]