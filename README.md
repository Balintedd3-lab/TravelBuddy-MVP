# TravelBuddy MVP (SWE6301)

## Full Folder Structure

```text
travelbuddy/
├── manage.py
├── requirements.txt
├── .env
├── .gitignore
├── README.md
├── travelbuddy/
├── accounts/
├── trips/
├── rsvps/
├── notifications/
├── templates/
└── static/
```

## MySQL Setup Commands

```sql
CREATE DATABASE travelbuddy_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'travelbuddy_user'@'localhost' IDENTIFIED BY 'travelbuddy_pass';
GRANT ALL PRIVILEGES ON travelbuddy_db.* TO 'travelbuddy_user'@'localhost';
FLUSH PRIVILEGES;
```

## Installation Steps

1. Create and activate virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy env file and update values:
   ```bash
   copy .env .env
   ```
4. Update `.env` DB credentials.
5. Run migrations:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```
6. Create admin user:
   ```bash
   python manage.py createsuperuser
   ```
7. Start server:
   ```bash
   python manage.py runserver
   ```

## MVP Feature Mapping

1. Registration/Login/Logout: `accounts/views.py`
2. Protected dashboard/trips: `@login_required` in views
3. Trip create/edit/cancel: `trips/views.py`
4. Ownership protection: edit/delete filters by `created_by=request.user`
5. Trip listing and search: `trips/views.py::trip_list`
6. Trip detail + RSVP controls: `trips/templates/trips/trip_detail.html`
7. RSVP model (accepted/declined/maybe): `rsvps/models.py`
8. Invite-by-username flow: `rsvps/views.py::invite_user`
9. Trip discussion comments: `trips/models.py::TripComment`
10. Notifications on create/edit/cancel/rsvp/invite: `trips/views.py` and `rsvps/views.py`
11. Bootstrap UI: `templates/base.html` + page templates
12. MySQL config: `travelbuddy/settings.py`
13. Tests: `accounts/tests.py`, `trips/tests.py`, `rsvps/tests.py`, `notifications/tests.py`
14. Admin panel: `trips/admin.py`, `rsvps/admin.py`, `notifications/admin.py`

## Security and Session Policy

- CSRF protection is enabled via Django middleware and `{% csrf_token %}` in forms.
- Login and registration include cache-based throttling (IP + identifier).
- For production (`DJANGO_ENV=production`), secure cookie and HTTPS settings are enabled:
  - `SESSION_COOKIE_SECURE=True`
  - `CSRF_COOKIE_SECURE=True`
  - HSTS and secure referrer policy
  - `X_FRAME_OPTIONS='DENY'`

## Notifications (In-App + Email)

- In-app notifications are stored in the `Notification` model and shown on the Notifications page.
- Email notifications are also sent when notification events occur (invite, update, cancellation, RSVP changes).
- Default development mode prints email to console:
  - `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend`
- To send real emails, set SMTP in `.env`:
  - `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`
  - `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`
  - `EMAIL_USE_TLS=True`
  - `NOTIFICATION_EMAIL_ENABLED=True`

