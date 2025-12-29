# Quick Auto-Assign Faculty Feature - Usage Guide

## Overview
The Quick Auto-Assign feature allows admins to automatically assign faculty members to a verification session directly from the session's edit page in Django Admin.

**Key Features:**
- ✓ Assign a specific number of faculty (default: 30)
- ✓ Assigns newest faculty first (by joining_date DESC)
- ✓ Prevents duplicate assignments
- ✓ Creates notifications for assigned faculty
- ✓ Shows real-time success/error messages
- ✓ One-click assignment without leaving the page

---

## How to Use

### Step 1: Log in to Admin
1. Go to Django Admin: `http://localhost:8000/admin/`
2. Log in with **ADMIN** or **OFFICE** user credentials

### Step 2: Open Verification Sessions
1. Click on **Verification Sessions** in the left menu
2. Click on the session you want to assign faculty to (or create a new one)

### Step 3: Use Quick Auto-Assign
When you open a session's edit page, you'll see a blue section titled **"Quick Auto-Assign Faculty"** below the session details.

**To assign faculty:**
1. Enter the **Number of Faculty to Assign** (default is 30)
   - Minimum: 1
   - Maximum: 100 (or more)
2. Click the blue **"Quick Auto-Assign"** button
3. Wait for the success message

### Step 4: Verify Assignment
- A success message will appear: `✓ Successfully assigned X faculty members.`
- The page will automatically refresh after 2 seconds
- You'll see the updated faculty list and assignment count

---

## Features & Details

### Assignment Logic
- Faculty are selected in order of **newest joining_date first**
- Example: If you have faculty1 (oldest) to faculty59 (newest), and select 10, you'll get the 10 newest faculty
- Already assigned faculty are skipped automatically
- No duplicate assignments

### Notifications
- Each assigned faculty receives a notification
- Notification message: "You have been auto-assigned to verification session: [SESSION_NAME]"
- Link takes them to `/verification/scanner/`

### Error Handling
- If a faculty member is already assigned, they're automatically skipped
- If an error occurs, you'll see: `❌ Error: [error message]`
- Partial assignments: If 5 out of 30 fail, the 25 successes are kept

### Permissions
- Only **ADMIN** and **OFFICE** users can use quick-assign
- Other users won't see the Quick Auto-Assign section
- The feature respects Django admin permissions

---

## Examples

### Example 1: Assign 30 newest faculty to a session
1. Open a session
2. Enter `30` in the "Number of Faculty to Assign" field
3. Click "Quick Auto-Assign"
4. ✓ 30 newest faculty are assigned (if available)

### Example 2: Assign only top 10 newest faculty
1. Open a session
2. Enter `10` in the field
3. Click "Quick Auto-Assign"
4. ✓ Only 10 newest faculty are assigned

### Example 3: Assign remaining faculty after first batch
1. First batch: Assign 30 faculty
2. Change number to `20`
3. Click "Quick Auto-Assign" again
4. ✓ 20 more faculty are assigned (different ones from first batch)

---

## Troubleshooting

### "❌ Error: Permission denied"
- You're not logged in as ADMIN or OFFICE user
- Solution: Log in with the correct user role

### "❌ Error: Session not found"
- The session was deleted or the URL is incorrect
- Solution: Refresh and try again, or select a different session

### Nothing happens when I click
- Check browser console for errors (press F12)
- Ensure JavaScript is enabled
- Try refreshing the page

### Assignments not showing
- Page hasn't refreshed yet (wait 2 seconds)
- Click refresh button manually
- Check "Faculty Assigned" column count

---

## Alternative: Bulk Action
If you want to assign faculty to multiple sessions at once:

1. Go to Verification Sessions list
2. Select multiple sessions (checkboxes)
3. Choose "Auto-assign all available faculty (newest first by joining date)" from the Action dropdown
4. Click "Go"
5. All selected sessions get all available faculty assigned

---

## Technical Details

### Endpoint
- URL: `/admin/verification/verificationsession/{session_id}/quick-assign/`
- Method: POST
- Parameter: `num_faculty` (integer)
- Response: JSON

### Database Operations
- Queries are optimized with `.exclude()` on ID list
- No N+1 queries
- Notifications created asynchronously (non-blocking)
- Assignments are atomic (all-or-nothing per faculty)

### Response Examples
**Success:**
```json
{
  "success": true,
  "assigned": 30,
  "errors": 0,
  "message": "Successfully assigned 30 faculty members."
}
```

**Error:**
```json
{
  "error": "Permission denied",
  "assigned": 0
}
```

---

## Current System Status

- ✓ 62 active STAFF faculty available for assignment
- ✓ 3 verification sessions available
- ✓ Quick-assign feature fully functional
- ✓ Auto-assign logic working (newest first)
- ✓ Notifications enabled
- ✓ Ready for production use
