from datetime import date
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import Group
from notifications.models import Notification
from rsvps.models import RSVP
from .models import Trip, TripComment


class TripTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner', password='pass12345')
        self.other = User.objects.create_user(username='other', password='pass12345')
        self.admin = User.objects.create_superuser(username='admin', email='admin@example.com', password='pass12345')
        organizer_group, _ = Group.objects.get_or_create(name='organizer')
        self.owner.groups.add(organizer_group)
        self.trip = Trip.objects.create(
            title='London Weekend',
            destination='London',
            start_date=date(2026, 7, 1),
            end_date=date(2026, 7, 4),
            description='Short city trip',
            meeting_point='Kings Cross',
            estimated_budget=500,
            max_participants=10,
            category='weekend',
            status='planned',
            created_by=self.owner,
        )

    def test_trip_creation(self):
        self.assertEqual(Trip.objects.count(), 1)

    def test_trip_edit_permission(self):
        self.client.login(username='other', password='pass12345')
        response = self.client.get(reverse('trip_edit', args=[self.trip.pk]))
        self.assertEqual(response.status_code, 404)

    def test_trip_create_requires_login(self):
        response = self.client.get(reverse('trip_create'))
        self.assertEqual(response.status_code, 302)

    def test_dashboard_role_redirect_for_admin(self):
        self.client.login(username='admin', password='pass12345')
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(response, reverse('admin_analytics'))

    def test_notification_created_on_trip_create(self):
        self.client.login(username='owner', password='pass12345')
        self.client.post(reverse('trip_create'), {
            'title': 'Paris Trip',
            'destination': 'Paris',
            'start_date': '2026-08-01',
            'end_date': '2026-08-03',
            'description': 'Fun',
            'meeting_point': 'Airport',
            'estimated_budget': 700,
            'max_participants': 8,
            'category': 'weekend',
            'status': 'planned',
        })
        self.assertTrue(Notification.objects.filter(user=self.owner, message__icontains='created').exists())

    def test_rsvp_create_and_update(self):
        self.client.login(username='other', password='pass12345')
        self.client.post(reverse('update_rsvp', args=[self.trip.pk]), {'status': 'maybe'})
        rsvp = RSVP.objects.get(trip=self.trip, user=self.other)
        self.assertEqual(rsvp.status, 'maybe')
        self.client.post(reverse('update_rsvp', args=[self.trip.pk]), {'status': 'accepted'})
        rsvp.refresh_from_db()
        self.assertEqual(rsvp.status, 'accepted')

    def test_invite_user_flow(self):
        self.client.login(username='owner', password='pass12345')
        self.client.post(reverse('invite_user', args=[self.trip.pk]), {'username': 'other'})
        self.assertTrue(RSVP.objects.filter(trip=self.trip, user=self.other).exists())

    def test_comment_post(self):
        RSVP.objects.create(trip=self.trip, user=self.other, status='pending')
        self.client.login(username='other', password='pass12345')
        self.client.post(reverse('trip_detail', args=[self.trip.pk]), {'add_comment': '1', 'comment': 'Looking forward'})
        self.assertTrue(TripComment.objects.filter(trip=self.trip, user=self.other).exists())

    def test_analytics_requires_superuser(self):
        self.client.login(username='other', password='pass12345')
        response = self.client.get(reverse('admin_analytics'))
        self.assertEqual(response.status_code, 403)

    def test_cancel_notifies_participants(self):
        RSVP.objects.create(trip=self.trip, user=self.other, status='accepted')
        self.client.login(username='owner', password='pass12345')
        self.client.post(reverse('trip_delete', args=[self.trip.pk]))
        self.assertTrue(Notification.objects.filter(user=self.other, trip=self.trip, notification_type='cancellation').exists())

    def test_trip_detail_forbidden_for_non_invited_non_creator(self):
        outsider = User.objects.create_user(username='outsider', password='pass12345')
        self.client.login(username='outsider', password='pass12345')
        response = self.client.get(reverse('trip_detail', args=[self.trip.pk]))
        self.assertEqual(response.status_code, 403)

    def test_trip_list_filters_and_pagination(self):
        self.client.login(username='owner', password='pass12345')
        for index in range(12):
            Trip.objects.create(
                title=f'Trip {index}',
                destination='Rome',
                start_date=date(2026, 8, 1),
                end_date=date(2026, 8, 5),
                description='d',
                meeting_point='m',
                estimated_budget=100 + index,
                max_participants=5,
                category='weekend',
                status='planned',
                created_by=self.owner,
            )
        response = self.client.get(reverse('trip_list'), {'q': 'Trip', 'status': 'planned', 'page': 2})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['page_obj'].has_previous())

    def test_dashboard_permissions_matrix(self):
        organizer_group, _ = Group.objects.get_or_create(name='organizer')
        traveler = User.objects.create_user(username='traveler', password='pass12345')
        organizer = User.objects.create_user(username='organizerx', password='pass12345')
        organizer.groups.add(organizer_group)

        self.client.login(username='traveler', password='pass12345')
        traveler_response = self.client.get(reverse('dashboard'))
        self.assertEqual(traveler_response.status_code, 200)
        self.assertTemplateUsed(traveler_response, 'trips/dashboard_traveler.html')

        self.client.logout()
        self.client.login(username='organizerx', password='pass12345')
        organizer_response = self.client.get(reverse('dashboard'))
        self.assertEqual(organizer_response.status_code, 200)
        self.assertTemplateUsed(organizer_response, 'trips/dashboard_organizer.html')

    def test_my_trips_traveler_only(self):
        traveler = User.objects.create_user(username='travonly', password='pass12345')
        RSVP.objects.create(trip=self.trip, user=traveler, status='accepted')
        self.client.login(username='travonly', password='pass12345')
        allowed = self.client.get(reverse('my_trips'))
        self.assertEqual(allowed.status_code, 200)

        self.client.logout()
        self.client.login(username='owner', password='pass12345')
        forbidden = self.client.get(reverse('my_trips'))
        self.assertEqual(forbidden.status_code, 403)

    def test_cache_invalidation_after_trip_create(self):
        cache.set('home_stats_payload', {'a': 1}, timeout=60)
        cache.set('admin_analytics_payload', {'a': 1}, timeout=60)
        self.client.login(username='owner', password='pass12345')
        self.client.post(reverse('trip_create'), {
            'title': 'Cache Trip',
            'destination': 'Berlin',
            'start_date': '2026-10-01',
            'end_date': '2026-10-05',
            'description': 'Cache',
            'meeting_point': 'Gate',
            'estimated_budget': 700,
            'max_participants': 6,
            'category': 'weekend',
            'status': 'planned',
        })
        self.assertIsNone(cache.get('home_stats_payload'))
        self.assertIsNone(cache.get('admin_analytics_payload'))
