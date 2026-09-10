from django.contrib import admin
from .models import UserDB
from django.contrib.auth.admin import UserAdmin
# Register your models here.

admin.site.register(UserDB)

class CasinoUserAdmin(admin.ModelAdmin):
    list_display = ("username", "email", "balance", "is_verified", "date_joined")
    list_filter = ("is_verified", "is_staff", "is_active")
    search_fields = ("username", "email")