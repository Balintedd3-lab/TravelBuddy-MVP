from django.contrib.auth.models import User
from django.core.cache import cache
from django.db.models import Count
from django.shortcuts import render

from rsvps.models import RSVP
from trips.models import Trip


def home_view(request):
    cache_key = 'home_stats_payload'
    cached_payload = cache.get(cache_key)
    if cached_payload:
        return render(request, 'home.html', cached_payload)

    total_trips = Trip.objects.filter(is_deleted=False).count()
    total_travelers = User.objects.filter(is_active=True).count()
    total_rsvps = RSVP.objects.count()
    accepted_rsvps = RSVP.objects.filter(status='accepted').count()

    satisfaction_score = 0
    if total_rsvps > 0:
        satisfaction_score = round((accepted_rsvps / total_rsvps) * 100)

    top_destinations = (
        Trip.objects.filter(is_deleted=False).values('destination')
        .annotate(total=Count('id'))
        .order_by('-total')[:3]
    )

    context = {
        'total_trips': total_trips,
        'total_travelers': total_travelers,
        'satisfaction_score': satisfaction_score,
        'top_destinations': top_destinations,
    }
    cache.set(cache_key, context, 60)
    return render(request, 'home.html', context)
