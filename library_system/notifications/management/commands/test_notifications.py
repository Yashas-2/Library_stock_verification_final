"""
Management command to test the notification system
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from notifications.utils import (
    notify_user, notify_admins, notify_office_staff, 
    notify_faculty, get_unread_count
)

User = get_user_model()


class Command(BaseCommand):
    help = 'Test the notification system by sending test notifications'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user',
            type=str,
            help='Username to send test notification to',
        )
        parser.add_argument(
            '--role',
            type=str,
            choices=['admin', 'office', 'staff'],
            help='Send test notification to all users of this role',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Send test notification to all users',
        )

    def handle(self, *args, **options):
        if options['user']:
            try:
                user = User.objects.get(username=options['user'])
                notify_user(
                    user,
                    'This is a test notification from the Library Verification System',
                    link='/dashboard/'
                )
                self.stdout.write(
                    self.style.SUCCESS(f'Test notification sent to {user.username}')
                )
            except User.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'User {options["user"]} does not exist')
                )
        
        elif options['role']:
            role_map = {
                'admin': ('ADMIN', notify_admins),
                'office': ('OFFICE', notify_office_staff),
                'staff': ('STAFF', notify_faculty),
            }
            
            role_code, notify_func = role_map[options['role']]
            notify_func(
                f'Test notification for all {options["role"]} users',
                link='/dashboard/'
            )
            count = User.objects.filter(role=role_code, is_active=True).count()
            self.stdout.write(
                self.style.SUCCESS(
                    f'Test notification sent to {count} {options["role"]} user(s)'
                )
            )
        
        elif options['all']:
            for user in User.objects.filter(is_active=True):
                notify_user(
                    user,
                    'This is a test notification for all active users',
                    link='/dashboard/'
                )
            count = User.objects.filter(is_active=True).count()
            self.stdout.write(
                self.style.SUCCESS(f'Test notification sent to {count} user(s)')
            )
        
        else:
            # Show notification statistics
            self.stdout.write(self.style.SUCCESS('Notification System Status:'))
            self.stdout.write('=' * 50)
            
            for user in User.objects.filter(is_active=True)[:10]:
                unread = get_unread_count(user)
                self.stdout.write(
                    f'{user.username}: {unread} unread notification(s)'
                )
            
            if User.objects.filter(is_active=True).count() > 10:
                self.stdout.write('... (showing first 10 users)')
