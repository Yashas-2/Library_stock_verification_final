# Notification System Documentation

## Overview

The notification system provides real-time notifications to users within the Library Verification System. It includes:

- **In-app notifications** displayed in the navigation bar
- **Automatic notifications** triggered by system events
- **Manual notifications** that can be sent programmatically
- **Admin interface** for managing notifications

## Features

### 1. Real-time Notifications
- Notifications are polled every 30 seconds via AJAX
- Bell icon in the top navigation bar shows unread count
- Dropdown menu displays recent unread notifications
- Notifications can be marked as read individually or all at once

### 2. Notification Types

The system automatically creates notifications for:

- **Faculty Assignment**: When a faculty member is assigned to a verification session
- **Session Creation**: When a new verification session is created (notifies office staff)
- **Report Status Changes**:
  - When a report is submitted for approval (notifies admins)
  - When a report is approved (notifies the creator)
  - When a report is rejected (notifies the creator)

### 3. User Interface

#### Notification Bell (Navigation Bar)
- Shows unread notification count
- Clicking opens a dropdown with recent notifications
- "Show All Notifications" link navigates to full notification list

#### Notification List Page
- Accessible at `/notifications/all/`
- Shows all notifications (read and unread)
- Pagination support (20 notifications per page)
- Mark individual notifications as read
- Mark all notifications as read at once

## API Endpoints

### Get Notifications
```
GET /notifications/get_notifications/
```
Returns unread notifications for the current user in JSON format.

**Response:**
```json
{
  "notifications": [
    {
      "id": 1,
      "message": "You have been assigned to verification session: Spring 2024",
      "timestamp": "2024-11-21 10:30:00",
      "link": "/verification/scanner/"
    }
  ],
  "count": 1
}
```

### Mark Notification as Read
```
POST /notifications/mark_as_read/
```
**Parameters:**
- `notification_id`: ID of the notification to mark as read

### Mark All Notifications as Read
```
POST /notifications/mark_all_as_read/
```
Marks all unread notifications for the current user as read.

## Programmatic Usage

### Sending Notifications

Import the notification utilities:

```python
from notifications.utils import (
    notify_user,
    notify_admins,
    notify_office_staff,
    notify_faculty,
    notify_multiple_users
)
```

#### Send to a Single User
```python
from notifications.utils import notify_user

notify_user(
    user_object,
    'Your report has been approved',
    link='/reports/detail/123/'
)
```

#### Send to All Admins
```python
from notifications.utils import notify_admins

notify_admins(
    'New report pending approval',
    link='/reports/detail/123/'
)
```

#### Send to All Office Staff
```python
from notifications.utils import notify_office_staff

notify_office_staff(
    'New verification session created',
    link='/verification/session/456/'
)
```

#### Send to All Faculty
```python
from notifications.utils import notify_faculty

notify_faculty(
    'New scanning guidelines available',
    link='/guidelines/'
)
```

#### Send to Multiple Users
```python
from notifications.utils import notify_multiple_users

users = User.objects.filter(department='Computer Science')
notify_multiple_users(
    users,
    'Department meeting scheduled',
    link='/meetings/789/'
)
```

### Utility Functions

#### Get Unread Count
```python
from notifications.utils import get_unread_count

count = get_unread_count(user)
```

#### Clear Notifications
```python
from notifications.utils import clear_user_notifications

# Mark as read
clear_user_notifications(user, mark_read=True)

# Delete
clear_user_notifications(user, mark_read=False)
```

## Admin Interface

Access the notification admin at `/admin/notifications/notification/`

### Features:
- View all notifications
- Filter by read status and date
- Search by recipient or message
- Bulk actions to mark as read/unread
- Message preview in list view

## Management Commands

### Test Notifications

Send test notifications to verify the system is working:

```bash
# Show notification statistics
python manage.py test_notifications

# Send to specific user
python manage.py test_notifications --user username

# Send to all users of a role
python manage.py test_notifications --role admin
python manage.py test_notifications --role office
python manage.py test_notifications --role staff

# Send to all active users
python manage.py test_notifications --all
```

## Automatic Signals

The system uses Django signals to automatically create notifications:

### 1. Faculty Assignment Signal
**Trigger:** When a faculty member is assigned to a verification session  
**Recipient:** The assigned faculty member  
**File:** `notifications/signals.py`

### 2. Session Creation Signal
**Trigger:** When a new verification session is created  
**Recipients:** All office staff  
**File:** `notifications/signals.py`

### 3. Report Status Change Signal
**Trigger:** When a report's status changes  
**Recipients:**
- Admins (when status = PENDING_APPROVAL)
- Report creator (when status = APPROVED or REJECTED)  
**File:** `notifications/signals.py`

## Database Model

### Notification Model

```python
class Notification(models.Model):
    recipient = ForeignKey(User)
    message = TextField()
    is_read = BooleanField(default=False)
    timestamp = DateTimeField(auto_now_add=True)
    link = URLField(blank=True, null=True)
```

## Frontend Integration

### JavaScript (main.js)

The notification system uses jQuery to:
1. Fetch notifications every 30 seconds
2. Update the notification badge count
3. Display notifications in the dropdown
4. Mark notifications as read when clicked

### Key Functions:
- `fetchNotifications()`: Retrieves unread notifications
- `getCookie(name)`: Helper for CSRF token

## Customization

### Adding New Notification Triggers

1. Import notification utils in your view/signal:
```python
from notifications.utils import notify_user, notify_admins
```

2. Call the notification function:
```python
notify_user(
    user,
    'Your custom message',
    link='/optional/link/'
)
```

### Customizing Notification Display

Edit `templates/notifications/notification_list.html` to change the layout and styling of the notification list page.

### Customizing Dropdown Display

Edit `templates/base.html` (lines 134-143) to change the notification dropdown appearance.

## Best Practices

1. **Keep messages concise**: Notification messages should be brief and clear
2. **Include relevant links**: Always provide a link to the relevant page
3. **Use appropriate recipients**: Send to the right role or specific users
4. **Don't overuse**: Only send notifications for important events
5. **Test before deploying**: Use the test_notifications command to verify

## Troubleshooting

### Notifications not appearing
1. Check browser console for JavaScript errors
2. Verify notification creation in Django admin
3. Check that jQuery is loaded before main.js

### Notification count not updating
1. Verify the notification polling is running (check browser network tab)
2. Check for CSRF token issues
3. Ensure user is authenticated

### Signals not firing
1. Verify signals are imported in `notifications/apps.py`
2. Check that the app is properly registered in INSTALLED_APPS
3. Look for errors in Django logs

## Future Enhancements

Potential improvements:
- Email notifications
- Push notifications
- Notification categories/types
- Notification preferences per user
- Real-time updates using WebSockets
- Notification history with search
- Bulk delete functionality
