from django import forms
from django.utils import timezone
from .models import Trip, TripComment


class TripForm(forms.ModelForm):
    class Meta:
        model = Trip
        fields = [
            'title', 'destination', 'start_date', 'end_date', 'description',
            'meeting_point', 'estimated_budget', 'max_participants', 'category', 'status'
        ]
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        today = timezone.now().date()
        if start_date and start_date < today:
            raise forms.ValidationError('Start date cannot be in the past.')
        if start_date and end_date and end_date < start_date:
            raise forms.ValidationError('End date must be on or after start date.')
        return cleaned_data

    def clean_start_date(self):
        start_date = self.cleaned_data['start_date']
        if self.instance.pk and timezone.now().date() > self.instance.start_date:
            raise forms.ValidationError('Trips that already started cannot be edited.')
        return start_date


class TripCommentForm(forms.ModelForm):
    class Meta:
        model = TripComment
        fields = ['comment']
        widgets = {'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Write a comment...'})}
