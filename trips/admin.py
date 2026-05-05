from django.contrib import admin
from .models import Trip, TripComment, TripImage, AuditLog

admin.site.register(Trip)
admin.site.register(TripComment)
admin.site.register(TripImage)
admin.site.register(AuditLog)
