from django.shortcuts import redirect
from django.urls import reverse
from django.conf import settings

class MustChangePasswordMiddleware:
    """Redirect authenticated users who must change password to the password change page.

    This middleware checks `request.user.must_change_password` and if True redirects the user
    to the `accounts:password_change` URL unless they are already on an allowed path.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)
        try:
            must_change = bool(getattr(user, 'must_change_password', False))
        except Exception:
            must_change = False

        # Paths that should be allowed without redirect
        allowed_paths = [
            reverse('accounts:password_change'),
            reverse('accounts:password_change_done'),
            settings.LOGIN_URL if settings.LOGIN_URL else '/accounts/login/',
        ]

        # Always allow admin and static/media paths
        if request.path.startswith('/admin/') or request.path.startswith(settings.STATIC_URL) or request.path.startswith(settings.MEDIA_URL):
            return self.get_response(request)

        if user and user.is_authenticated and must_change:
            if request.path not in allowed_paths:
                return redirect('accounts:password_change')

        return self.get_response(request)
