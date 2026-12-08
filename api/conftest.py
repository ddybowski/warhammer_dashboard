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


@pytest.fixture(autouse=True)
def _media_root(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path / "media")


@pytest.fixture
def other_user(django_user_model, password):
    return django_user_model.objects.create_user(email="ork@example.com", username="waaagh", password=password)


@pytest.fixture
def other_client(other_user):
    from apps.accounts.services import issue_tokens

    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {issue_tokens(other_user)['access']}")
    return client


@pytest.fixture
def paint(db):
    from apps.catalog.models import Paint, PaintBrand, PaintRange

    brand = PaintBrand.objects.create(name="Citadel")
    paint_range = PaintRange.objects.create(brand=brand, name="Base")
    return Paint.objects.create(range=paint_range, name="Macragge Blue", type="base", hex_color="#0F3D7C")


@pytest.fixture
def paint2(paint):
    from apps.catalog.models import Paint

    return Paint.objects.create(range=paint.range, name="Abaddon Black", type="base", hex_color="#231F20")


@pytest.fixture
def technique(db):
    from apps.catalog.models import Technique

    return Technique.objects.get(name="Baza")


@pytest.fixture
def miniature(db):
    from apps.catalog.models import GameSystem, Miniature

    system = GameSystem.objects.create(name="Warhammer 40,000")
    return Miniature.objects.create(name="Intercessor", game_system=system)


@pytest.fixture
def catalog_tool(db):
    from apps.catalog.models import Tool

    return Tool.objects.create(name="Pędzel rozmiar 2", category="brush")


@pytest.fixture
def png_file():
    import io

    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image

    def make(name="foto.png"):
        buf = io.BytesIO()
        Image.new("RGB", (8, 8), "red").save(buf, format="PNG")
        return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")

    return make
