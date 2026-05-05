from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from notifications.models import Notification
from notifications.services import create_notification_once
from rsvps.models import RSVP
from travelbuddy.cache_utils import invalidate_all_dashboard_caches
from .forms import TripCommentForm, TripForm
from .models import AuditLog, Trip


def _resolve_role(user):
    if user.is_superuser:
        return 'admin'
    if user.groups.filter(name='organizer').exists():
        return 'organizer'
    return 'traveler'


@login_required
def dashboard(request):
    role = _resolve_role(request.user)
    if role == 'admin':
        return redirect('admin_analytics')
    if role == 'organizer':
        return organizer_dashboard(request)
    return traveler_dashboard(request)


@login_required
def organizer_dashboard(request):
    my_trips = Trip.objects.filter(created_by=request.user, is_deleted=False).order_by('start_date')
    invited_rsvps = RSVP.objects.filter(user=request.user).select_related('trip').order_by('trip__start_date')
    upcoming_trips = Trip.objects.filter(
        Q(created_by=request.user) | Q(rsvps__user=request.user)
    ).filter(start_date__gte=timezone.now().date(), is_deleted=False).distinct().order_by('start_date')[:5]

    accepted_count = invited_rsvps.filter(status='accepted').count()
    declined_count = invited_rsvps.filter(status='declined').count()
    maybe_count = invited_rsvps.filter(status='maybe').count()
    invitations_pending = invited_rsvps.filter(status='pending').count()

    today = timezone.now().date()
    start_of_week = today - timedelta(days=today.weekday())
    start_of_prev_week = start_of_week - timedelta(days=7)
    end_of_prev_week = start_of_week - timedelta(days=1)
    trips_this_week = my_trips.filter(created_at__date__gte=start_of_week).count()
    trips_last_week = my_trips.filter(created_at__date__gte=start_of_prev_week, created_at__date__lte=end_of_prev_week).count()

    recent_notifications = Notification.objects.filter(user=request.user).order_by('-created_at')[:5]
    activity_feed = AuditLog.objects.filter(user=request.user).order_by('-created_at')[:8]
    upcoming_owned = my_trips.filter(start_date__gte=today).count()
    total_participants = RSVP.objects.filter(trip__created_by=request.user, status='accepted').count()

    context = {
        'my_trips': my_trips,
        'total_trips': my_trips.count(),
        'upcoming_trips': upcoming_trips,
        'invitations': invited_rsvps,
        'accepted_count': accepted_count,
        'declined_count': declined_count,
        'maybe_count': maybe_count,
        'invitations_pending': invitations_pending,
        'trips_this_week': trips_this_week,
        'trips_last_week': trips_last_week,
        'upcoming_owned': upcoming_owned,
        'total_participants': total_participants,
        'recent_notifications': recent_notifications,
        'activity_feed': activity_feed,
    }
    return render(request, 'trips/dashboard_organizer.html', context)


@login_required
def traveler_dashboard(request):
    invited_rsvps = RSVP.objects.filter(user=request.user).select_related('trip').order_by('trip__start_date')
    upcoming_trips = Trip.objects.filter(
        rsvps__user=request.user
    ).filter(start_date__gte=timezone.now().date(), is_deleted=False).distinct().order_by('start_date')[:5]
    accepted_count = invited_rsvps.filter(status='accepted').count()
    declined_count = invited_rsvps.filter(status='declined').count()
    maybe_count = invited_rsvps.filter(status='maybe').count()
    pending_count = invited_rsvps.filter(status='pending').count()
    recent_notifications = Notification.objects.filter(user=request.user).order_by('-created_at')[:6]
    activity_feed = AuditLog.objects.filter(user=request.user).order_by('-created_at')[:8]

    context = {
        'invitations': invited_rsvps,
        'upcoming_trips': upcoming_trips,
        'accepted_count': accepted_count,
        'declined_count': declined_count,
        'maybe_count': maybe_count,
        'pending_count': pending_count,
        'recent_notifications': recent_notifications,
        'activity_feed': activity_feed,
    }
    return render(request, 'trips/dashboard_traveler.html', context)


@login_required
def my_trips(request):
    if _resolve_role(request.user) != 'traveler':
        raise PermissionDenied('Only traveler users can access My Trips.')
    scope = request.GET.get('scope', 'upcoming')
    accepted_rsvps = RSVP.objects.filter(
        user=request.user,
        status='accepted',
        trip__is_deleted=False,
    ).select_related('trip', 'trip__created_by').order_by('trip__start_date')
    today = timezone.now().date()
    if scope == 'past':
        accepted_rsvps = accepted_rsvps.filter(trip__end_date__lt=today)
    else:
        scope = 'upcoming'
        accepted_rsvps = accepted_rsvps.filter(trip__end_date__gte=today)
    accepted_trips = [item.trip for item in accepted_rsvps]
    return render(request, 'trips/my_trips.html', {'accepted_trips': accepted_trips, 'scope': scope})


@login_required
def trip_list(request):
    query = request.GET.get('q', '')
    status_filter = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')
    min_budget = request.GET.get('min_budget', '')
    max_budget = request.GET.get('max_budget', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    trips = Trip.objects.select_related('created_by').filter(is_deleted=False).order_by('start_date')
    if _resolve_role(request.user) == 'organizer':
        trips = trips.filter(created_by=request.user)
    if not status_filter:
        trips = trips.exclude(status='cancelled')
    if query:
        trips = trips.filter(Q(title__icontains=query) | Q(destination__icontains=query))
    if status_filter:
        trips = trips.filter(status=status_filter)
    if category_filter:
        trips = trips.filter(category=category_filter)
    if min_budget:
        trips = trips.filter(estimated_budget__gte=min_budget)
    if max_budget:
        trips = trips.filter(estimated_budget__lte=max_budget)
    if date_from:
        trips = trips.filter(start_date__gte=date_from)
    if date_to:
        trips = trips.filter(end_date__lte=date_to)

    paginator = Paginator(trips, 9)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'trips/trip_list.html', {
        'trips': page_obj,
        'page_obj': page_obj,
        'query': query,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'min_budget': min_budget,
        'max_budget': max_budget,
        'date_from': date_from,
        'date_to': date_to,
        'status_choices': Trip.STATUS_CHOICES,
        'category_choices': Trip.CATEGORY_CHOICES,
    })


@login_required
def trip_detail(request, pk):
    trip = get_object_or_404(Trip, pk=pk, is_deleted=False)
    is_creator = trip.created_by_id == request.user.id
    is_invited = RSVP.objects.filter(trip=trip, user=request.user).exists()
    if not (is_creator or is_invited):
        raise PermissionDenied('You are not allowed to view this trip.')

    participant_stats = trip.rsvps.values('status').annotate(total=Count('id'))
    user_rsvp = RSVP.objects.filter(trip=trip, user=request.user).first()
    participants = RSVP.objects.filter(trip=trip).select_related('user')
    comments = trip.comments.filter(is_deleted=False).select_related('user').order_by('-created_at')
    invited_user_ids = set(participants.values_list('user_id', flat=True))
    available_invite_users = []
    if request.user == trip.created_by:
        available_invite_users = User.objects.filter(is_active=True).exclude(
            id__in=invited_user_ids.union({request.user.id})
        ).order_by('username')

    if request.method == 'POST' and 'add_comment' in request.POST:
        comment_form = TripCommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.trip = trip
            comment.user = request.user
            comment.save()
            AuditLog.objects.create(user=request.user, trip=trip, action='comment_add', details='Added trip comment')
            messages.success(request, 'Comment added.')
            return redirect('trip_detail', pk=trip.pk)
    else:
        comment_form = TripCommentForm()

    return render(request, 'trips/trip_detail.html', {
        'trip': trip,
        'participant_stats': participant_stats,
        'user_rsvp': user_rsvp,
        'participants': participants,
        'comments': comments,
        'comment_form': comment_form,
        'available_invite_users': available_invite_users,
    })


@login_required
def trip_create(request):
    if request.method == 'POST':
        form = TripForm(request.POST)
        if form.is_valid():
            trip = form.save(commit=False)
            trip.created_by = request.user
            trip.save()
            create_notification_once(
                user=request.user,
                trip=trip,
                message=f"You created a new trip: {trip.title}",
                notification_type='update',
            )
            AuditLog.objects.create(user=request.user, trip=trip, action='trip_create', details='Created trip')
            invalidate_all_dashboard_caches()
            messages.success(request, 'Trip created successfully.')
            return redirect('trip_detail', pk=trip.pk)
    else:
        form = TripForm()
    return render(request, 'trips/trip_create.html', {'form': form})


@login_required
def trip_edit(request, pk):
    trip = get_object_or_404(Trip, pk=pk, created_by=request.user, is_deleted=False)
    if request.method == 'POST':
        form = TripForm(request.POST, instance=trip)
        if form.is_valid():
            updated_trip = form.save()
            create_notification_once(
                user=request.user,
                trip=updated_trip,
                message=f"Trip updated: {updated_trip.title}",
                notification_type='update',
            )
            AuditLog.objects.create(user=request.user, trip=updated_trip, action='trip_update', details='Updated trip')
            invalidate_all_dashboard_caches()
            messages.success(request, 'Trip updated successfully.')
            return redirect('trip_detail', pk=trip.pk)
    else:
        form = TripForm(instance=trip)
    return render(request, 'trips/trip_edit.html', {'form': form, 'trip': trip})


@login_required
def trip_delete(request, pk):
    trip = get_object_or_404(Trip, pk=pk, created_by=request.user, is_deleted=False)
    if request.method == 'POST':
        trip.status = 'cancelled'
        trip.is_deleted = False
        trip.save()
        create_notification_once(
            user=request.user,
            trip=trip,
            message=f"Trip cancelled: {trip.title}",
            notification_type='cancellation',
        )
        participant_ids = RSVP.objects.filter(trip=trip).exclude(user=request.user).values_list('user_id', flat=True)
        participant_users = User.objects.filter(id__in=participant_ids)
        for participant_user in participant_users:
            create_notification_once(
                user=participant_user,
                trip=trip,
                message=f"Trip cancelled by organizer: {trip.title}",
                notification_type='cancellation',
            )
        AuditLog.objects.create(user=request.user, trip=trip, action='trip_cancel', details='Cancelled trip')
        invalidate_all_dashboard_caches()
        messages.success(request, 'Trip cancelled successfully.')
        return redirect('trip_list')
    return render(request, 'trips/trip_confirm_delete.html', {'trip': trip})


@login_required
def admin_analytics(request):
    if not request.user.is_superuser:
        raise PermissionDenied('Superuser access required.')

    cache_key = 'admin_analytics_payload'
    cached_payload = cache.get(cache_key)
    if cached_payload:
        return render(request, 'trips/admin_analytics.html', cached_payload)

    total_users = User.objects.count()
    total_trips = Trip.objects.filter(is_deleted=False).count()
    total_rsvps = RSVP.objects.count()
    total_notifications = Notification.objects.count()

    trips_by_status = list(Trip.objects.filter(is_deleted=False).values('status').annotate(total=Count('id')).order_by('status'))
    rsvps_by_status = list(RSVP.objects.values('status').annotate(total=Count('id')).order_by('status'))
    top_organizers = User.objects.annotate(trip_count=Count('created_trips')).order_by('-trip_count')[:5]
    latest_trips = Trip.objects.filter(is_deleted=False).select_related('created_by').order_by('-created_at')[:6]
    recent_activity = AuditLog.objects.select_related('user', 'trip').order_by('-created_at')[:10]

    context = {
        'total_users': total_users,
        'total_trips': total_trips,
        'total_rsvps': total_rsvps,
        'total_notifications': total_notifications,
        'trips_by_status': trips_by_status,
        'rsvps_by_status': rsvps_by_status,
        'top_organizers': top_organizers,
        'latest_trips': latest_trips,
        'recent_activity': recent_activity,
    }
    cache.set(cache_key, context, 60)
    return render(request, 'trips/admin_analytics.html', context)
