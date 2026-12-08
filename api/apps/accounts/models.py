from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, username, password, **extra_fields):
        if not email:
            raise ValueError("Adres e-mail jest wymagany")
        if not username:
            raise ValueError("Nazwa użytkownika jest wymagana")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, username, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, username, password, **extra_fields)

    def create_superuser(self, email, username, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_email_verified", True)
        if not extra_fields["is_staff"] or not extra_fields["is_superuser"]:
            raise ValueError("Superużytkownik musi mieć is_staff=True i is_superuser=True")
        return self._create_user(email, username, password, **extra_fields)

    def get_by_natural_key(self, email):
        return self.get(email__iexact=email)


def avatar_upload_to(instance, filename):
    return f"avatars/{instance.pk or 'new'}/{filename}"


class User(AbstractBaseUser, PermissionsMixin):
    """Konto użytkownika. Logowanie e-mailem, `username` to publiczny nick w społeczności."""

    email = models.EmailField("e-mail", unique=True)
    username = models.CharField(
        "nazwa użytkownika",
        max_length=30,
        unique=True,
        validators=[UnicodeUsernameValidator()],
        help_text="Publiczny nick: do 30 znaków, litery, cyfry i @/./+/-/_",
    )
    display_name = models.CharField("wyświetlana nazwa", max_length=60, blank=True)
    bio = models.TextField("o mnie", max_length=1000, blank=True)
    avatar = models.ImageField("awatar", upload_to=avatar_upload_to, blank=True)

    is_email_verified = models.BooleanField("e-mail potwierdzony", default=False)
    is_active = models.BooleanField("aktywny", default=True)
    is_staff = models.BooleanField("dostęp do panelu admina", default=False)
    date_joined = models.DateTimeField("data rejestracji", default=timezone.now)

    objects = UserManager()

    EMAIL_FIELD = "email"
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        verbose_name = "użytkownik"
        verbose_name_plural = "użytkownicy"
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique"),
            models.UniqueConstraint(Lower("username"), name="accounts_user_username_ci_unique"),
        ]

    def __str__(self):
        return self.username

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.lower()
        super().save(*args, **kwargs)
