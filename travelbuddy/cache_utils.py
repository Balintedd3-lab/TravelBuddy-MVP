from django.core.cache import cache


def invalidate_home_cache():
    cache.delete('home_stats_payload')


def invalidate_analytics_cache():
    cache.delete('admin_analytics_payload')


def invalidate_all_dashboard_caches():
    invalidate_home_cache()
    invalidate_analytics_cache()
