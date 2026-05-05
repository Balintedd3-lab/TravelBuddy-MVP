from datetime import date

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from rsvps.models import RSVP
from trips.models import Trip


class HomeStatsTests(TestCase):
    def test_home_stats_from_database(self):
        cache.clear()
        owner = User.objects.create_user(username='ownerh', password='pass12345')
        traveler = User.objects.create_user(username='travelerh', password='pass12345')
        trip = Trip.objects.create(
            title='Home Stats Trip',
            destination='Madrid',
            start_date=date(2026, 8, 10),
            end_date=date(2026, 8, 15),
            description='Trip',
            meeting_point='Center',
            estimated_budget=500,
            max_participants=6,
            category='weekend',
            status='planned',
            created_by=owner,
        )
        RSVP.objects.create(trip=trip, user=traveler, status='accepted')

        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.context['total_trips'], 1)
        self.assertGreaterEqual(response.context['total_travelers'], 2)
        self.assertGreaterEqual(response.context['satisfaction_score'], 0)
