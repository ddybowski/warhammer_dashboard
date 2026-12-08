import pytest
from django.core.cache import cache
from rest_framework.test import APIClient


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()  # reset limitów (throttling) między testami
    yield


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def password():
    return "Malowanie123!"


@pytest.fixture
def user(django_user_model, password):
    return django_user_model.objects.create_user(email="marine@example.com", username="ultramarine", password=password)


@pytest.fixture
def auth_client(api_client, user):
    from apps.accounts.services import issue_tokens

    tokens = issue_tokens(user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    api_client.tokens = tokens
    return api_client
