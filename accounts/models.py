from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        MANAGEMENT = 'MANAGEMENT', 'College Management'
        STAFF = 'STAFF', 'Staff'
        STUDENT = 'STUDENT', 'Student'

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices)
    must_change_password = models.BooleanField(default=False)
    is_active_account = models.BooleanField(default=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
