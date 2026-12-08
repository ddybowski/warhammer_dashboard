import logging

from django.conf import settings
from django.core.mail import send_mail
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from .tokens import email_verification_token, encode_uid, password_reset_token

logger = logging.getLogger(__name__)


def issue_tokens(user) -> dict:
    refresh = RefreshToken.for_user(user)
    refresh["username"] = user.username
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


def revoke_all_tokens(user) -> None:
    """Wylogowuje użytkownika ze wszystkich urządzeń (unieważnia wszystkie refresh tokeny)."""
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)


def _send(subject: str, message: str, user) -> bool:
    """Wysyła maila; błąd serwera pocztowego jest logowany, ale nie przerywa żądania."""
    try:
        send_mail(subject=subject, message=message, from_email=None, recipient_list=[user.email])
        return True
    except Exception:
        logger.exception("Nie udało się wysłać maila '%s' do %s", subject, user.email)
        return False


def send_verification_email(user) -> None:
    url = settings.EMAIL_VERIFY_URL.format(uid=encode_uid(user), token=email_verification_token.make_token(user))
    _send(
        subject="Potwierdź adres e-mail – Warhammer Painting Hub",
        message=(
            f"Cześć {user.username}!\n\n"
            f"Aby potwierdzić adres e-mail, otwórz link:\n{url}\n\n"
            "Jeśli to nie Ty zakładałeś konto, zignoruj tę wiadomość."
        ),
        user=user,
    )


def send_password_reset_email(user) -> None:
    url = settings.PASSWORD_RESET_URL.format(uid=encode_uid(user), token=password_reset_token.make_token(user))
    _send(
        subject="Reset hasła – Warhammer Painting Hub",
        message=(
            f"Cześć {user.username}!\n\n"
            f"Aby ustawić nowe hasło, otwórz link:\n{url}\n\n"
            "Jeśli nie prosiłeś o reset hasła, zignoruj tę wiadomość."
        ),
        user=user,
    )
