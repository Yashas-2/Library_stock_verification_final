"""
Notification utility functions for creating and sending notifications
"""
from .models import Notification
from django.contrib.auth import get_user_model

User = get_user_model()


def create_notification(recipient, message, link=None):
    """
    Create a notification for a specific user
    
    Args:
        recipient: User object or user ID
        message: str - Notification message
        link: str - Optional URL link for the notification
    
    Returns:
        Notification object
    """
    if isinstance(recipient, int):
        recipient = User.objects.get(id=recipient)
    
    notification = Notification.objects.create(
        recipient=recipient,
        message=message,
        link=link
    )
    return notification


def notify_user(user, message, link=None):
    """
    Send notification to a single user
    
    Args:
        user: User object
        message: str - Notification message
        link: str - Optional URL link
    """
    return create_notification(user, message, link)


def notify_multiple_users(users, message, link=None):
    """
    Send the same notification to multiple users
    
    Args:
        users: QuerySet or list of User objects
        message: str - Notification message
        link: str - Optional URL link
    
    Returns:
        List of created Notification objects
    """
    notifications = []
    for user in users:
        notifications.append(create_notification(user, message, link))
    return notifications


def notify_role(role, message, link=None):
    """
    Send notification to all users with a specific role
    
    Args:
        role: str - User role (ADMIN, OFFICE, STAFF)
        message: str - Notification message
        link: str - Optional URL link
    
    Returns:
        List of created Notification objects
    """
    users = User.objects.filter(role=role, is_active=True)
    return notify_multiple_users(users, message, link)


def notify_admins(message, link=None):
    """Send notification to all admin users"""
    return notify_role('ADMIN', message, link)


def notify_office_staff(message, link=None):
    """Send notification to all office staff users"""
    return notify_role('OFFICE', message, link)


def notify_faculty(message, link=None):
    """Send notification to all faculty/staff members"""
    return notify_role('STAFF', message, link)


def clear_user_notifications(user, mark_read=True):
    """
    Clear notifications for a user
    
    Args:
        user: User object
        mark_read: bool - If True, mark as read; if False, delete them
    """
    notifications = Notification.objects.filter(recipient=user, is_read=False)
    if mark_read:
        notifications.update(is_read=True)
    else:
        notifications.delete()


def get_unread_count(user):
    """Get count of unread notifications for a user"""
    return Notification.objects.filter(recipient=user, is_read=False).count()
