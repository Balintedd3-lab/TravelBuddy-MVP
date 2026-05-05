from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from notifications.models import Notification
from notifications.services import create_notification_once
from trips.models import Trip
from trips.models import AuditLog
from travelbuddy.cache_utils import invalidate_all_dashboard_caches
from .forms import InviteUserForm
from .models import RSVP


@login_required
@require_POST
def update_rsvp(request, trip_pk):
    trip = get_object_or_404(Trip, pk=trip_pk)
    status = request.POST.get('status')
    if status not in ['accepted', 'declined', 'maybe', 'pending']:
        messages.error(request, 'Invalid RSVP option.')
        return redirect('trip_detail', pk=trip.pk)

    rsvp, created = RSVP.objects.get_or_create(trip=trip, user=request.user)
    rsvp.status = status
    rsvp.responded_at = timezone.now() if status != 'pending' else None
    rsvp.save()

    create_notification_once(
        user=trip.created_by,
        trip=trip,
        message=f'{request.user.username} set RSVP to {status} for {trip.title}.',
        notification_type='update',
    )
    AuditLog.objects.create(user=request.user, trip=trip, action='rsvp_update', details=f'RSVP updated to {status}')
    invalidate_all_dashboard_caches()
    messages.success(request, 'RSVP created successfully.' if created else 'RSVP updated successfully.')
    return redirect('trip_detail', pk=trip.pk)


@login_required
@require_POST
def invite_user(request, trip_pk):
    trip = get_object_or_404(Trip, pk=trip_pk, created_by=request.user)
    selected_user_ids = request.POST.getlist('user_ids')
    if selected_user_ids:
        invited_count = 0
        selected_users = User.objects.filter(id__in=selected_user_ids, is_active=True).exclude(id=request.user.id)
        for invited_user in selected_users:
            _, created = RSVP.objects.get_or_create(trip=trip, user=invited_user)
            if created:
                create_notification_once(
                    user=invited_user,
                    trip=trip,
                    message=f"You were invited to trip: {trip.title}",
                    notification_type='invite',
                )
                invited_count += 1
                AuditLog.objects.create(user=request.user, trip=trip, action='invite_send', details=f'Invited {invited_user.username}')
        if invited_count:
            messages.success(request, f'{invited_count} user(s) invited successfully.')
        else:
            messages.info(request, 'No new users were invited.')
        invalidate_all_dashboard_caches()
    else:
        form = InviteUserForm(request.POST)
        if form.is_valid():
            usernames = [item.strip() for item in form.cleaned_data['username'].split(',') if item.strip()]
            usernames = usernames[:20]
            invited_count = 0
            missing_users = []
            for username in usernames:
                try:
                    invited_user = User.objects.get(username=username)
                    if invited_user == request.user:
                        continue
                    _, created = RSVP.objects.get_or_create(trip=trip, user=invited_user)
                    if created:
                        create_notification_once(
                            user=invited_user,
                            trip=trip,
                            message=f"You were invited to trip: {trip.title}",
                            notification_type='invite',
                        )
                        invited_count += 1
                        AuditLog.objects.create(user=request.user, trip=trip, action='invite_send', details=f'Invited {username}')
                except User.DoesNotExist:
                    missing_users.append(username)
        if invited_count:
            messages.success(request, f'{invited_count} user(s) invited successfully.')
        else:
            messages.info(request, 'No new users were invited.')
        if missing_users:
            messages.warning(request, f'User(s) not found: {", ".join(missing_users[:8])}')
        invalidate_all_dashboard_caches()
    return redirect('trip_detail', pk=trip.pk)
