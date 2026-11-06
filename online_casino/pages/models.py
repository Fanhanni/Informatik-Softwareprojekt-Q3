from decimal import Decimal

from django.db import models
from django.contrib.auth.models import User


class Profile(models.Model):
    user = models.OneToOneField(
        "auth.User", on_delete=models.CASCADE, related_name="profile"
    )
    date_of_birth = models.DateField(null=True, blank=True)
    phone_number = models.CharField(max_length=32, blank=True)

    # Play money. Never change this directly in game code: use the helpers in
    # pages/wallet.py (debit / credit), which keep every change atomic.
    balance = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("1000.00")
    )

    def __str__(self):
        return f"Profile of '{self.user.username}'"
