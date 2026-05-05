from django.contrib.auth.models import User
from django.db import models
from django.db.models import Q


class Trip(models.Model):
    CATEGORY_CHOICES = [
        ('weekend', 'Weekend Getaway'),
        ('retreat', 'Company Retreat'),
        ('student', 'Student Trip'),
        ('family', 'Family Trip'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('planned', 'Planned'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]

    title = models.CharField(max_length=200)
    destination = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField()
    description = models.TextField(blank=True)
    meeting_point = models.CharField(max_length=255)
    estimated_budget = models.DecimalField(max_digits=10, decimal_places=2)
    max_participants = models.PositiveIntegerField(default=20)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_trips')
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['start_date']),
            models.Index(fields=['status']),
            models.Index(fields=['category']),
            models.Index(fields=['created_by']),
            models.Index(fields=['created_by', 'status']),
        ]
        constraints = [
            models.CheckConstraint(check=Q(max_participants__gt=0), name='trip_max_participants_gt_0'),
            models.CheckConstraint(check=Q(end_date__gte=models.F('start_date')), name='trip_end_date_gte_start_date'),
        ]

    def __str__(self):
        return self.title

    def confirmed_count(self):
        return self.rsvps.filter(status='accepted').count()

    def occupancy_percent(self):
        if self.max_participants <= 0:
            return 0
        return min(100, int((self.confirmed_count() / self.max_participants) * 100))


class TripComment(models.Model):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    comment = models.TextField()
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['trip', 'created_at']),
        ]

    def __str__(self):
        return f'Comment by {self.user.username} on {self.trip.title}'


class TripImage(models.Model):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='trip_images/')
    caption = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Image for {self.trip.title}'


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('trip_create', 'Trip Create'),
        ('trip_update', 'Trip Update'),
        ('trip_cancel', 'Trip Cancel'),
        ('rsvp_update', 'RSVP Update'),
        ('invite_send', 'Invite Send'),
        ('comment_add', 'Comment Add'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='audit_logs')
    trip = models.ForeignKey(Trip, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['action']),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.action}'
