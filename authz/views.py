# authz/views.py
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import UserSignUpForm, LoginForm
from .models import User

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('authz:dashboard')
    if request.method == 'POST':
        form = UserSignUpForm(request.POST)
        if form.is_valid():
            # Use manager to ensure behavior consistency (alternative)
            data = form.cleaned_data
            # create user via manager to set unique id and flags properly
            user = User.objects.create_user(
                email=data['email'],
                name=data.get('name', ''),
                role=data['role'],
                password=data['password1'],
            )
            # Attach extra profile fields
            if data['role'] == 'patient':
                user.patient_profile.age = data.get('age') or None
                user.patient_profile.gender = data.get('gender') or ''
                user.patient_profile.blood_group = data.get('blood_group') or ''
                user.patient_profile.save()
            else:
                user.doctor_profile.specialization = data.get('specialization') or ''
                user.doctor_profile.experience_years = data.get('experience_years') or None
                user.doctor_profile.qualification = data.get('qualification') or ''
                user.doctor_profile.save()

            # If doctor -> show info that approval is required
            if user.role == 'doctor' and not user.is_approved:
                messages.success(request, "Signup successful. Your doctor account needs admin approval before you can log in.")
                return redirect('authz:login')
            else:
                # auto-login patient
                login(request, user)
                return redirect('authz:dashboard')
    else:
        form = UserSignUpForm()
    return render(request, 'authz/signup.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('authz:dashboard')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            # Restrict unapproved doctors
            if user.role == 'doctor' and not user.is_approved and not user.is_superuser:
                messages.error(request, "Your doctor account is not yet approved by admin. Please wait for approval.")
                return redirect('authz:login')
            login(request, user)
            return redirect('authz:dashboard')
    else:
        form = LoginForm()
    return render(request, 'authz/login.html', {'form': form})

@login_required
def dashboard_view(request):
    user = request.user
    if user.role == 'patient':
        # show patient dashboard
        return render(request, 'dashboard/patient_dashboard.html', {'user': user})
    elif user.role == 'doctor':
        # show doctor dashboard
        return render(request, 'dashboard/doctor_dashboard.html', {'user': user})
    else:
        return render(request, 'dashboard/dashboard.html', {'user': user})

def logout_view(request):
    logout(request)
    return redirect('authz:login')