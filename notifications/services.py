from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from .models import Notification


def _send_notification_email(user, trip, message):
    if not getattr(settings, 'NOTIFICATION_EMAIL_ENABLED', True):
        return
    if not user.email:
        return

    subject = 'TravelBuddy Notification'
    trip_line = f'Trip: {trip.title}\n' if trip else ''
    body = (
        f'Hello {user.username},\n\n'
        f'{message}\n\n'
        f'{trip_line}'
        'Please login to TravelBuddy to view details.\n'
    )
    send_mail(
        subject=subject,
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )


def create_notification_once(user, trip, message, notification_type='update', dedupe_seconds=120):
    threshold = timezone.now() - timedelta(seconds=dedupe_seconds)
    exists = Notification.objects.filter(
        user=user,
        trip=trip,
        message=message,
        notification_type=notification_type,
        created_at__gte=threshold,
    ).exists()

    if not exists:
        notification = Notification.objects.create(
            user=user,
            trip=trip,
            message=message,
            notification_type=notification_type,
        )
        _send_notification_email(user, trip, message)
        return notification
    return None
