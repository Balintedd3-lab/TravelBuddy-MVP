from django import forms


class InviteUserForm(forms.Form):
    username = forms.CharField(
        max_length=500,
        widget=forms.TextInput(attrs={'placeholder': 'username1, username2, username3'}),
        help_text='Invite one or more users with comma-separated usernames.',
    )
