# authz/models.py
import uuid
from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser, PermissionsMixin, BaseUserManager
)

ROLE_CHOICES = (
    ('patient', 'Patient'),
    ('doctor', 'Doctor'),
)

def generate_unique_id(prefix: str):
    # e.g., PAT-8C4D1 or DOC-9A7B2
    short = uuid.uuid4().hex[:6].upper()
    return f"{prefix}-{short}"

class UserManager(BaseUserManager):
    def create_user(self, email, name=None, role='patient', password=None, **extra_fields):
        if not email:
            raise ValueError("Users must have an email address")
        email = self.normalize_email(email)
        user = self.model(email=email, name=name or '', role=role, **extra_fields)

        # assign unique id
        if role == 'patient':
            user.unique_id = generate_unique_id('PAT')
        else:
            user.unique_id = generate_unique_id('DOC')

        # for doctors, is_approved remains False by default — admin will set True
        if role == 'doctor':
            user.is_approved = False

        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        u = self.create_user(email, name=name, role='doctor', password=password, **extra_fields)
        # make sure superuser is approved and active
        u.is_approved = True
        u.is_active = True
        u.save(using=self._db)
        return u

class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True, max_length=255)
    name = models.CharField(max_length=150, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='patient')
    unique_id = models.CharField(max_length=20, unique=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    # Only meaningful for doctors
    is_approved = models.BooleanField(default=False)

    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    def __str__(self):
        return f"{self.email} ({self.unique_id})"

# Profiles
class PatientProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='patient_profile')
    age = models.PositiveIntegerField(null=True, blank=True)
    gender = models.CharField(max_length=20, blank=True)
    blood_group = models.CharField(max_length=10, blank=True)
    contact_number = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return f"PatientProfile: {self.user.email}"

class DoctorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='doctor_profile')
    specialization = models.CharField(max_length=150, blank=True)
    experience_years = models.PositiveIntegerField(null=True, blank=True)
    qualification = models.CharField(max_length=255, blank=True)
    contact_number = models.CharField(max_length=30, blank=True)
    institution = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"DoctorProfile: {self.user.email}"
