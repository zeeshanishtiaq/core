# authz/forms.py
from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import User, PatientProfile, DoctorProfile

class UserSignUpForm(forms.ModelForm):
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Confirm password', widget=forms.PasswordInput)
    role = forms.ChoiceField(choices=(('patient','Patient'),('doctor','Doctor')), widget=forms.RadioSelect)

    # doctor-specific fields
    specialization = forms.CharField(required=False)
    experience_years = forms.IntegerField(required=False, min_value=0)
    qualification = forms.CharField(required=False)

    # patient-specific fields
    age = forms.IntegerField(required=False, min_value=0)
    gender = forms.CharField(required=False)
    blood_group = forms.CharField(required=False)

    class Meta:
        model = User
        fields = ('email', 'name', 'role')

    def clean_password2(self):
        p1 = self.cleaned_data.get('password1')
        p2 = self.cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Passwords don't match")
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        # Unique ID assigned in manager during create_user - but here we created instance directly
        # So set unique_id depending on role:
        if not user.unique_id:
            if user.role == 'patient':
                user.unique_id = generate_id('PAT')
            else:
                user.unique_id = generate_id('DOC')
        # For doctors, ensure is_approved False
        if user.role == 'doctor':
            user.is_approved = False

        if commit:
            user.save()
            # create profile
            if user.role == 'patient':
                PatientProfile.objects.create(
                    user=user,
                    age=self.cleaned_data.get('age'),
                    gender=self.cleaned_data.get('gender') or '',
                    blood_group=self.cleaned_data.get('blood_group') or ''
                )
            else:
                DoctorProfile.objects.create(
                    user=user,
                    specialization=self.cleaned_data.get('specialization') or '',
                    experience_years=self.cleaned_data.get('experience_years'),
                    qualification=self.cleaned_data.get('qualification') or ''
                )
        return user

# helper to generate id in forms (local)
import uuid
def generate_id(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:6].upper()}"

class LoginForm(AuthenticationForm):
    username = forms.EmailField(label='Email')
    # password input from parent
