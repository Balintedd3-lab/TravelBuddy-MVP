def current_route_info(request):
    match = getattr(request, 'resolver_match', None)
    user_role = ''
    if getattr(request, 'user', None) and request.user.is_authenticated:
        if request.user.is_superuser:
            user_role = 'admin'
        elif request.user.groups.filter(name='organizer').exists():
            user_role = 'organizer'
        else:
            user_role = 'traveler'
    return {
        'current_url_name': match.url_name if match else '',
        'trip_nav_names': ['trip_list', 'trip_detail', 'trip_create', 'trip_edit', 'trip_delete'],
        'notification_nav_names': ['notifications_list', 'mark_notification_read'],
        'user_role': user_role,
    }
