from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["-date_joined"]
    list_display = ["username", "email", "display_name", "is_email_verified", "is_staff", "is_active", "date_joined"]
    list_filter = ["is_staff", "is_superuser", "is_active", "is_email_verified"]
    search_fields = ["username", "email", "display_name"]
    readonly_fields = ["date_joined", "last_login"]
    fieldsets = [
        (None, {"fields": ["email", "username", "password"]}),
        ("Profil", {"fields": ["display_name", "bio", "avatar", "is_email_verified"]}),
        ("Uprawnienia", {"fields": ["is_active", "is_staff", "is_superuser", "groups", "user_permissions"]}),
        ("Daty", {"fields": ["last_login", "date_joined"]}),
    ]
    add_fieldsets = [
        (None, {"classes": ["wide"], "fields": ["email", "username", "password1", "password2"]}),
    ]
