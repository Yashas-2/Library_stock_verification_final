from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, FacultyInvitation
from django.urls import path
from django.template.response import TemplateResponse
from django.shortcuts import redirect
from django.contrib import messages
from django.utils.html import format_html
import datetime

try:
    import openpyxl
except Exception:
    openpyxl = None

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'department', 'joining_date', 'is_active']
    list_filter = ['role', 'is_active', 'department', 'joining_date']
    search_fields = ['username', 'email', 'first_name', 'last_name', 'employee_id']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'employee_id', 'department', 'phone', 'joining_date', 
                      'is_active_verifier', 'profile_picture')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'employee_id', 'department', 'phone', 'joining_date')
        }),
    )

    change_list_template = 'admin/accounts/user/change_list.html'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('import-faculty/', self.admin_site.admin_view(self.import_faculty_view), name='accounts_user_import_faculty'),
        ]
        return custom_urls + urls

    def import_faculty_view(self, request):
        if request.method == 'POST':
            if openpyxl is None:
                messages.error(request, 'openpyxl is not installed on the environment.')
                return redirect('admin:accounts_user_changelist')

            excel_file = request.FILES.get('excel_file')
            if not excel_file:
                messages.error(request, 'No file uploaded.')
                return redirect('admin:accounts_user_changelist')

            try:
                wb = openpyxl.load_workbook(excel_file)
                ws = wb.active
            except Exception as e:
                messages.error(request, f'Failed to read Excel file: {e}')
                return redirect('admin:accounts_user_changelist')

            # Read header row to map columns
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                messages.error(request, 'Excel file is empty.')
                return redirect('admin:accounts_user_changelist')

            header = [str(h).strip() if h is not None else '' for h in rows[0]]
            # expected headers (examples): employee_id, first_name, last_name, email, department, phone, joining_date
            created = 0
            updated = 0
            errors = []

            for row_idx, row in enumerate(rows[1:], start=2):
                try:
                    data = {header[i].lower(): row[i] for i in range(len(header)) if header[i]}

                    employee_id = data.get('employee_id') or data.get('id')
                    first_name = data.get('first_name') or data.get('firstname') or ''
                    last_name = data.get('last_name') or data.get('lastname') or ''
                    email = data.get('email')
                    department = data.get('department') or ''
                    phone = data.get('phone') or ''
                    joining_date = data.get('joining_date') or data.get('date')

                    if joining_date and isinstance(joining_date, datetime.datetime):
                        joining_date = joining_date.date()

                    # Determine username: use name as username (first+last), fallback to email or employee_id
                    base_username = None
                    name_combined = (str(first_name).strip() + str(last_name).strip()).strip()
                    if name_combined:
                        base_username = ''.join(name_combined.split()).lower()
                    elif email:
                        base_username = str(email).split('@')[0]
                    elif employee_id:
                        base_username = str(employee_id)

                    if not base_username:
                        raise ValueError('Missing name/email/employee_id for username generation')

                    # If a user with same email or employee_id exists, update; else create
                    user_qs = None
                    if email:
                        user_qs = User.objects.filter(email__iexact=email)
                    if not user_qs or not user_qs.exists():
                        if employee_id:
                            user_qs = User.objects.filter(employee_id=str(employee_id))

                    if user_qs and user_qs.exists():
                        user = user_qs.first()
                        user.first_name = first_name or user.first_name
                        user.last_name = last_name or user.last_name
                        user.email = email or user.email
                        user.department = department or user.department
                        user.phone = phone or user.phone
                        if joining_date:
                            user.joining_date = joining_date
                        user.role = 'STAFF'
                        if employee_id:
                            user.employee_id = str(employee_id)
                        # ensure role is STAFF
                        # update password to joining_date if provided
                        if joining_date:
                            try:
                                pwd = joining_date.strftime('%Y%m%d') if hasattr(joining_date, 'strftime') else str(joining_date)
                                user.set_password(pwd)
                                user.must_change_password = True
                            except Exception:
                                pass

                        user.save()
                        updated += 1
                    else:
                        # Create new user and set username based on name; make sure it's unique
                        username = base_username
                        counter = 0
                        while User.objects.filter(username=username).exists():
                            counter += 1
                            username = f"{base_username}{counter}"

                        user = User.objects.create(username=username,
                                                   first_name=first_name or '',
                                                   last_name=last_name or '',
                                                   email=email or '',
                                                   department=department or '',
                                                   phone=phone or '',
                                                   role='STAFF')
                        if employee_id:
                            user.employee_id = str(employee_id)
                        if joining_date:
                            user.joining_date = joining_date

                            # Set password to joining_date in YYYYMMDD format when available
                            if joining_date:
                                try:
                                    pwd = joining_date.strftime('%Y%m%d') if hasattr(joining_date, 'strftime') else str(joining_date)
                                    user.set_password(pwd)
                                    user.must_change_password = True
                                except Exception:
                                    user.set_unusable_password()
                                    user.must_change_password = False
                            else:
                                user.set_unusable_password()
                                user.must_change_password = False

                        user.save()
                        created += 1
                except Exception as ex:
                    errors.append(f'Row {row_idx}: {ex}')

            msg_parts = []
            if created:
                msg_parts.append(f'Created {created} users')
            if updated:
                msg_parts.append(f'Updated {updated} users')
            if errors:
                msg_parts.append(f'Errors: {len(errors)} (see logs)')

            messages.success(request, '; '.join(msg_parts) or 'No changes made.')
            if errors:
                # add as info for visibility
                for e in errors[:10]:
                    messages.info(request, e)

            return redirect('admin:accounts_user_changelist')

        # GET: render a simple page with upload hint
        context = dict(
            self.admin_site.each_context(request),
            title='Import Faculty from Excel',
        )
        return TemplateResponse(request, 'admin/accounts/import_faculty.html', context)

    def save_model(self, request, obj, form, change):
        """When admin creates a new user via admin, auto-generate username from name
        and set password to joining_date (YYYYMMDD) for STAFF users if not provided.
        """
        is_new = not change
        if is_new and getattr(obj, 'role', None) == 'STAFF':
            # Ensure username is name-based if not provided
            if not obj.username:
                name_combined = (str(obj.first_name).strip() + str(obj.last_name).strip()).strip()
                if name_combined:
                    base_username = ''.join(name_combined.split()).lower()
                elif obj.email:
                    base_username = str(obj.email).split('@')[0]
                elif obj.employee_id:
                    base_username = str(obj.employee_id)
                else:
                    base_username = None

                if base_username:
                    username = base_username
                    counter = 0
                    while User.objects.filter(username=username).exists():
                        counter += 1
                        username = f"{base_username}{counter}"
                    obj.username = username

            # Set password to joining_date if available
            joining_date = getattr(obj, 'joining_date', None)
            if joining_date:
                try:
                    pwd = joining_date.strftime('%Y%m%d') if hasattr(joining_date, 'strftime') else str(joining_date)
                    obj.set_password(pwd)
                except Exception:
                    obj.set_unusable_password()
            else:
                # fallback: leave password handling to admin (or unusable)
                if not obj.has_usable_password():
                    obj.set_unusable_password()

        super().save_model(request, obj, form, change)

@admin.register(FacultyInvitation)
class FacultyInvitationAdmin(admin.ModelAdmin):
    list_display = ['faculty', 'status', 'invited_by', 'invitation_date', 'response_date']
    list_filter = ['status', 'invitation_date']
    search_fields = ['faculty__first_name', 'faculty__last_name', 'faculty__username']
    date_hierarchy = 'invitation_date'