from django.urls import path
from django.contrib.auth import views as auth_views

from . import views

app_name = 'accounts'

urlpatterns = [
    # Authentication
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('profile/edit/', views.ProfileEditView.as_view(), name='profile_edit'),
    path('password_change/', auth_views.PasswordChangeView.as_view(template_name='accounts/password_change_form.html'), name='password_change'),
    path('password_change/done/', auth_views.PasswordChangeDoneView.as_view(template_name='accounts/password_change_done.html'), name='password_change_done'),
    
    # Dashboard routes
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    
    # Faculty Management (Office/Admin only)
    path('faculty/', views.FacultyListView.as_view(), name='faculty_list'),
    path('faculty/create/', views.FacultyCreateView.as_view(), name='faculty_create'),
    path('faculty/invite/', views.InviteFacultyView.as_view(), name='invite_faculty'),
    path('faculty/<int:pk>/', views.FacultyDetailView.as_view(), name='faculty_detail'),
    path('faculty/<int:pk>/toggle-status/', views.toggle_faculty_status, name='toggle_faculty_status'),
    
    # Session switching
    path('switch-session/', views.switch_active_session, name='switch_session'),
    
    # Invitations
    path('invitations/', views.InvitationListView.as_view(), name='invitation_list'),
    path('invitations/<int:pk>/respond/', views.respond_to_invitation, name='respond_invitation'),
]