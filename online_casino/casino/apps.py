from django.apps import AppConfig
from django.db.models.signals import post_migrate

class CasinoConfig(AppConfig):
    name = "casino"


class CasinoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "casino"

    def ready(self):
        post_migrate.connect(create_default_superusers, sender=self)


def create_default_superusers(sender, **kwargs):
    from django.contrib.auth import get_user_model
    import os

    User = get_user_model()

    admins = [
        {
            "username": "admin1",
            "email": "admin1@example.com",
            "password": os.environ.get("ADMIN1_PASSWORD", "changeme1"),
        },
        {
            "username": "admin2",
            "email": "admin2@example.com",
            "password": os.environ.get("ADMIN2_PASSWORD", "changeme2"),
        },
        {
            "username": "admin3",
            "email": "admin3@example.com",
            "password": os.environ.get("ADMIN3_PASSWORD", "changeme3"),
        },
    ]

    for admin in admins:
        if not User.objects.filter(username=admin["username"]).exists():
            User.objects.create_superuser(
                username=admin["username"],
                email=admin["email"],
                password=admin["password"],
            )
            print(f"Created superuser: {admin['username']}")