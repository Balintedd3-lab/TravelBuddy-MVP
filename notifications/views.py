from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from trips.models import Trip
from rsvps.models import RSVP
from .models import Notification


@login_required
def notifications_list(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'notifications/notifications.html', {'notifications': notifications})


@login_required
@require_POST
def mark_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    notification.is_read = True
    notification.save()
    return redirect(request.POST.get('next', 'notifications_list'))


@login_required
def open_notification(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=['is_read'])
    if notification.trip_id:
        trip = Trip.objects.filter(pk=notification.trip_id, is_deleted=False).first()
        if trip:
            allowed = (trip.created_by_id == request.user.id) or RSVP.objects.filter(trip=trip, user=request.user).exists()
            if allowed:
                return redirect('trip_detail', pk=notification.trip_id)
            messages.warning(request, 'You do not have permission to open this trip.')
            return redirect('notifications_list')
        messages.warning(request, 'This trip is no longer available.')
    return redirect('notifications_list')
