import re

import pytest
from django.core import mail

pytestmark = pytest.mark.django_db


def extract_uid_token(body):
    match = re.search(r"uid=([^&\s]+)&token=([^\s]+)", body)
    return match.group(1), match.group(2)


# --- rejestracja ---------------------------------------------------------------


def test_register_returns_tokens_and_sends_verification_email(api_client):
    res = api_client.post(
        "/api/auth/register/",
        {"email": "New@Example.com", "username": "painter", "password": "Malowanie123!"},
        format="json",
    )
    assert res.status_code == 201, res.data
    assert {"access", "refresh", "user"} <= res.data.keys()
    assert res.data["user"]["email"] == "new@example.com"
    assert res.data["user"]["is_email_verified"] is False
    assert len(mail.outbox) == 1
    assert "verify-email" in mail.outbox[0].body


def test_register_rejects_duplicate_email_and_username_case_insensitive(api_client, user):
    res = api_client.post(
        "/api/auth/register/",
        {"email": "MARINE@example.com", "username": "UltraMarine", "password": "Malowanie123!"},
        format="json",
    )
    assert res.status_code == 400
    assert "email" in res.data and "username" in res.data


def test_register_rejects_weak_password(api_client):
    res = api_client.post(
        "/api/auth/register/", {"email": "a@example.com", "username": "abc", "password": "123"}, format="json"
    )
    assert res.status_code == 400
    assert "password" in res.data or "non_field_errors" in res.data


# --- logowanie / tokeny --------------------------------------------------------


def test_login_with_email_case_insensitive(api_client, user, password):
    res = api_client.post("/api/auth/token/", {"email": "MARINE@example.com", "password": password}, format="json")
    assert res.status_code == 200, res.data
    assert res.data["user"]["username"] == "ultramarine"
    user.refresh_from_db()
    assert user.last_login is not None


def test_login_wrong_password(api_client, user):
    res = api_client.post("/api/auth/token/", {"email": user.email, "password": "zle"}, format="json")
    assert res.status_code == 401


def test_login_inactive_user(api_client, user, password):
    user.is_active = False
    user.save()
    res = api_client.post("/api/auth/token/", {"email": user.email, "password": password}, format="json")
    assert res.status_code == 401


def test_refresh_rotates_and_blacklists_old_token(api_client, user, password):
    tokens = api_client.post("/api/auth/token/", {"email": user.email, "password": password}, format="json").data
    res = api_client.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]}, format="json")
    assert res.status_code == 200
    assert res.data["refresh"] != tokens["refresh"]
    again = api_client.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]}, format="json")
    assert again.status_code == 401


def test_protected_endpoint_requires_token(api_client):
    assert api_client.get("/api/users/me/").status_code == 401


# --- wylogowanie ---------------------------------------------------------------


def test_logout_blacklists_refresh(auth_client):
    refresh = auth_client.tokens["refresh"]
    assert auth_client.post("/api/auth/logout/", {"refresh": refresh}, format="json").status_code == 204
    res = auth_client.post("/api/auth/token/refresh/", {"refresh": refresh}, format="json")
    assert res.status_code == 401


def test_logout_rejects_foreign_token(auth_client, django_user_model):
    from apps.accounts.services import issue_tokens

    other = django_user_model.objects.create_user(email="o@example.com", username="other", password="x")
    res = auth_client.post("/api/auth/logout/", {"refresh": issue_tokens(other)["refresh"]}, format="json")
    assert res.status_code == 400


def test_logout_all_revokes_every_device(auth_client, user):
    from apps.accounts.services import issue_tokens

    second_device = issue_tokens(user)["refresh"]
    assert auth_client.post("/api/auth/logout/all/").status_code == 204
    for refresh in (auth_client.tokens["refresh"], second_device):
        assert auth_client.post("/api/auth/token/refresh/", {"refresh": refresh}, format="json").status_code == 401


# --- hasło ---------------------------------------------------------------------


def test_change_password(auth_client, user, password):
    res = auth_client.post(
        "/api/auth/password/change/",
        {"old_password": password, "new_password": "NoweHaslo456!"},
        format="json",
    )
    assert res.status_code == 200
    assert {"access", "refresh"} <= res.data.keys()
    user.refresh_from_db()
    assert user.check_password("NoweHaslo456!")
    old = auth_client.post("/api/auth/token/refresh/", {"refresh": auth_client.tokens["refresh"]}, format="json")
    assert old.status_code == 401


def test_change_password_wrong_old(auth_client):
    res = auth_client.post(
        "/api/auth/password/change/", {"old_password": "zle", "new_password": "NoweHaslo456!"}, format="json"
    )
    assert res.status_code == 400


def test_password_reset_flow(api_client, user):
    assert api_client.post("/api/auth/password/reset/", {"email": user.email}, format="json").status_code == 204
    assert len(mail.outbox) == 1
    uid, token = extract_uid_token(mail.outbox[0].body)

    res = api_client.post(
        "/api/auth/password/reset/confirm/",
        {"uid": uid, "token": token, "new_password": "ZupelnieNowe789!"},
        format="json",
    )
    assert res.status_code == 204
    user.refresh_from_db()
    assert user.check_password("ZupelnieNowe789!")

    # token jednorazowy
    reuse = api_client.post(
        "/api/auth/password/reset/confirm/", {"uid": uid, "token": token, "new_password": "Inne999!!x"}, format="json"
    )
    assert reuse.status_code == 400


def test_password_reset_unknown_email_does_not_leak(api_client):
    res = api_client.post("/api/auth/password/reset/", {"email": "nikt@example.com"}, format="json")
    assert res.status_code == 204
    assert len(mail.outbox) == 0


# --- weryfikacja e-maila -------------------------------------------------------


def test_email_verification(api_client, user):
    from apps.accounts.services import send_verification_email

    send_verification_email(user)
    uid, token = extract_uid_token(mail.outbox[0].body)
    assert api_client.post("/api/auth/email/verify/", {"uid": uid, "token": token}, format="json").status_code == 204
    user.refresh_from_db()
    assert user.is_email_verified
    # po weryfikacji token przestaje działać
    assert api_client.post("/api/auth/email/verify/", {"uid": uid, "token": token}, format="json").status_code == 400


def test_email_verification_invalid_token(api_client, user):
    from apps.accounts.tokens import encode_uid

    res = api_client.post("/api/auth/email/verify/", {"uid": encode_uid(user), "token": "zly-token"}, format="json")
    assert res.status_code == 400


# --- profil --------------------------------------------------------------------


def test_me_get_and_patch(auth_client):
    assert auth_client.get("/api/users/me/").data["username"] == "ultramarine"
    payload = {"display_name": "Brat Kapitan", "bio": "Maluję Ultramarines"}
    res = auth_client.patch("/api/users/me/", payload, format="json")
    assert res.status_code == 200
    assert res.data["display_name"] == "Brat Kapitan"


def test_me_cannot_change_email_or_verified_flag(auth_client):
    auth_client.patch("/api/users/me/", {"email": "hack@example.com", "is_email_verified": True}, format="json")
    data = auth_client.get("/api/users/me/").data
    assert data["email"] == "marine@example.com"
    assert data["is_email_verified"] is False


def test_public_profile_hides_email(api_client, user):
    res = api_client.get("/api/users/UltraMarine/")
    assert res.status_code == 200
    assert "email" not in res.data


def test_delete_account_requires_password(auth_client, user, password, django_user_model):
    assert auth_client.delete("/api/users/me/", {"password": "zle"}, format="json").status_code == 400
    assert auth_client.delete("/api/users/me/", {"password": password}, format="json").status_code == 204
    assert not django_user_model.objects.filter(pk=user.pk).exists()


# --- throttling ----------------------------------------------------------------


def test_login_is_throttled(api_client, user, settings):
    from rest_framework.throttling import ScopedRateThrottle

    ScopedRateThrottle.THROTTLE_RATES = {"auth": "3/min"}
    try:
        codes = [
            api_client.post("/api/auth/token/", {"email": user.email, "password": "zle"}, format="json").status_code
            for _ in range(4)
        ]
    finally:
        ScopedRateThrottle.THROTTLE_RATES = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
    assert codes[-1] == 429
