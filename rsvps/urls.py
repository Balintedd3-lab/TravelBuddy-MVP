from django.urls import path
from . import views

urlpatterns = [
    path('trip/<int:trip_pk>/update/', views.update_rsvp, name='update_rsvp'),
    path('trip/<int:trip_pk>/invite/', views.invite_user, name='invite_user'),
]
