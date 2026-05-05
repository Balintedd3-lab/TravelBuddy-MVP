from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from notifications.models import Notification
from trips.models import Trip
from datetime import date
from .models import RSVP


class RSVPTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner2', password='pass12345')
        self.user = User.objects.create_user(username='guest2', password='pass12345')
        self.trip = Trip.objects.create(
            title='Team Retreat',
            destination='York',
            start_date=date(2026, 9, 1),
            end_date=date(2026, 9, 4),
            description='Retreat',
            meeting_point='Station',
            estimated_budget=900,
            max_participants=12,
            category='retreat',
            status='planned',
            created_by=self.owner,
        )

    def test_rsvp_requires_authentication(self):
        response = self.client.post(reverse('update_rsvp', args=[self.trip.pk]), {'status': 'accepted'})
        self.assertEqual(response.status_code, 302)

    def test_rsvp_notification_creation(self):
        self.client.login(username='guest2', password='pass12345')
        self.client.post(reverse('update_rsvp', args=[self.trip.pk]), {'status': 'accepted'})
        self.assertTrue(RSVP.objects.filter(trip=self.trip, user=self.user).exists())
        self.assertTrue(Notification.objects.filter(user=self.owner, trip=self.trip).exists())

    def test_update_rsvp_get_not_allowed(self):
        self.client.login(username='guest2', password='pass12345')
        response = self.client.get(reverse('update_rsvp', args=[self.trip.pk]))
        self.assertEqual(response.status_code, 405)

    def test_invite_get_not_allowed(self):
        self.client.login(username='owner2', password='pass12345')
        response = self.client.get(reverse('invite_user', args=[self.trip.pk]))
        self.assertEqual(response.status_code, 405)

    def test_bulk_invite_partial_success(self):
        extra = User.objects.create_user(username='guest3', password='pass12345')
        self.client.login(username='owner2', password='pass12345')
        response = self.client.post(reverse('invite_user', args=[self.trip.pk]), {'username': 'guest2,notexist,guest3'}, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(RSVP.objects.filter(trip=self.trip, user=self.user).exists())
        self.assertTrue(RSVP.objects.filter(trip=self.trip, user=extra).exists())
