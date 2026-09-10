from django.db import models

# Create your models here.
from django.contrib.auth.models import AbstractUser


class UserDB(AbstractUser):
    ROLE_CHOICES = [
        ("user", "User"),
        ("admin", "Admin"),
        # you can add more later, e.g. "support", "vip", etc.
    ]

    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default="user",
    )

    # Casino-specific fields (optional but common)
    date_of_birth = models.DateField(null=True, blank=True)
    balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
    )

    def is_admin(self):
        return self.role == "admin"

    def is_player(self):
        return self.role == "user"

    def __str__(self):
        return f"{self.username} ({self.role})"