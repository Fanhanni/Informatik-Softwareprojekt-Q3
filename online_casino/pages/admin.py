from django.contrib import admin
from django.apps import AppConfig
from pages.models import Profile
from pages.signals import CustomUserAdmin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

admin.site.register(Profile)

class ProfileInline(admin.StackedInline):
    model = Profile
    extra = 0
    can_delete = False


class CustomUserAdmin(UserAdmin):
    inlines = [ProfileInline]


class PagesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "pages"

    def ready(self):
        from . import signals