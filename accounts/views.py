from django.contrib import messages
from django.contrib.auth.models import Group
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.shortcuts import redirect, render
from .forms import ProfileForm, RegisterForm
from .models import UserProfile


def _is_rate_limited(request, scope, identifier='', limit=10, window=300):
    ip = request.META.get('REMOTE_ADDR', 'unknown')
    key = f'ratelimit:{scope}:{ip}:{identifier or "anon"}'
    current = cache.get(key, 0)
    if current >= limit:
        return True
    cache.set(key, current + 1, timeout=window)
    return False


def register_view(request):
    if request.method == 'POST':
        register_identifier = request.POST.get('username') or request.POST.get('email') or ''
        if _is_rate_limited(request, 'register', identifier=register_identifier.lower(), limit=8, window=300):
            messages.error(request, 'Too many registration attempts. Please try again in a few minutes.')
            return redirect('register')
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            role = form.cleaned_data.get('role', 'traveler')
            group, _ = Group.objects.get_or_create(name=role)
            user.groups.add(group)
            UserProfile.objects.get_or_create(user=user)
            login(request, user)
            messages.success(request, 'Registration successful.')
            return redirect('dashboard')
    else:
        initial_role = request.GET.get('role')
        if initial_role not in ['organizer', 'traveler']:
            initial_role = 'traveler'
        form = RegisterForm(initial={'role': initial_role})
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        if _is_rate_limited(request, 'login', identifier=(username or '').lower(), limit=15, window=300):
            messages.error(request, 'Too many login attempts. Please wait and try again.')
            return render(request, 'accounts/login.html')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        messages.error(request, 'Invalid username or password.')
    return render(request, 'accounts/login.html')


def logout_view(request):
    logout(request)
    return redirect('home')


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('profile')
    else:
        form = ProfileForm(instance=profile)
    return render(request, 'accounts/profile.html', {'form': form})
