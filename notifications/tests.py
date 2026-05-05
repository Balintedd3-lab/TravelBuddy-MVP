from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import Notification
from trips.models import Trip
from rsvps.models import RSVP
from datetime import date


class NotificationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='notifuser', password='pass12345')
        self.notification = Notification.objects.create(user=self.user, message='Test notification')

    def test_notifications_page_requires_login(self):
        response = self.client.get(reverse('notifications_list'))
        self.assertEqual(response.status_code, 302)

    def test_mark_read(self):
        self.client.login(username='notifuser', password='pass12345')
        self.client.post(reverse('mark_notification_read', args=[self.notification.pk]), {'next': reverse('notifications_list')})
        self.notification.refresh_from_db()
        self.assertTrue(self.notification.is_read)

    def test_mark_read_get_not_allowed(self):
        self.client.login(username='notifuser', password='pass12345')
        response = self.client.get(reverse('mark_notification_read', args=[self.notification.pk]))
        self.assertEqual(response.status_code, 405)

    def test_unread_notification_count_context_processor(self):
        self.client.login(username='notifuser', password='pass12345')
        response = self.client.get(reverse('home'))
        self.assertIn('unread_notifications_count', response.context)
        self.assertEqual(response.context['unread_notifications_count'], 1)

    def test_open_notification_redirects_to_trip(self):
        owner = User.objects.create_user(username='owner_n', password='pass12345')
        trip = Trip.objects.create(
            title='Notif Trip',
            destination='Rome',
            start_date=date(2026, 11, 1),
            end_date=date(2026, 11, 4),
            description='d',
            meeting_point='m',
            estimated_budget=500,
            max_participants=8,
            category='weekend',
            status='planned',
            created_by=owner,
        )
        notif = Notification.objects.create(user=self.user, trip=trip, message='Go to trip', notification_type='invite')
        RSVP.objects.create(trip=trip, user=self.user, status='pending')
        self.client.login(username='notifuser', password='pass12345')
        response = self.client.get(reverse('open_notification', args=[notif.pk]))
        self.assertRedirects(response, reverse('trip_detail', args=[trip.pk]))

    def test_open_notification_deleted_trip_fallback(self):
        owner = User.objects.create_user(username='owner_n2', password='pass12345')
        trip = Trip.objects.create(
            title='Old Trip',
            destination='Rome',
            start_date=date(2026, 11, 1),
            end_date=date(2026, 11, 4),
            description='d',
            meeting_point='m',
            estimated_budget=500,
            max_participants=8,
            category='weekend',
            status='cancelled',
            created_by=owner,
            is_deleted=True,
        )
        notif = Notification.objects.create(user=self.user, trip=trip, message='Old trip', notification_type='update')
        self.client.login(username='notifuser', password='pass12345')
        response = self.client.get(reverse('open_notification', args=[notif.pk]))
        self.assertRedirects(response, reverse('notifications_list'))
