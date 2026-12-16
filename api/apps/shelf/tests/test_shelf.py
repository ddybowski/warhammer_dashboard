import pytest

from apps.catalog.models import Miniature, MiniatureKind, Paint, Tool
from apps.shelf.models import ShelfMiniature, ShelfPaint, ShelfTool

pytestmark = pytest.mark.django_db

PAINTS = "/api/shelf/paints/"


def results(response):
    return response.data["results"]


@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("get", "/api/shelf/paints/"),
        ("put", "/api/shelf/paints/1/"),
        ("delete", "/api/shelf/paints/1/"),
        ("get", "/api/shelf/shopping-list/"),
        ("get", "/api/shelf/summary/"),
        ("get", "/api/shelf/tools/"),
        ("post", "/api/shelf/tools/"),
        ("get", "/api/shelf/miniatures/"),
        ("post", "/api/shelf/miniatures/"),
    ],
)
def test_shelf_requires_auth(api_client, method, url):
    assert getattr(api_client, method)(url).status_code == 401


# --- farby ---------------------------------------------------------------------------


def test_put_paint_creates_then_updates(auth_client, user, paint):
    created = auth_client.put(f"{PAINTS}{paint.pk}/", {"status": "owned"}, format="json")
    assert created.status_code == 201
    assert created.data["status"] == "owned" and created.data["paint"]["id"] == paint.pk
    updated = auth_client.put(f"{PAINTS}{paint.pk}/", {"status": "low"}, format="json")
    assert updated.status_code == 200 and updated.data["status"] == "low"
    assert ShelfPaint.objects.filter(user=user).count() == 1


def test_put_paint_errors(auth_client, paint):
    assert auth_client.put(f"{PAINTS}999999/", {"status": "owned"}, format="json").status_code == 404
    assert auth_client.put(f"{PAINTS}{paint.pk}/", {"status": "zly"}, format="json").status_code == 400
    paint.is_active = False
    paint.save()
    assert auth_client.put(f"{PAINTS}{paint.pk}/", {"status": "owned"}, format="json").status_code == 404


def test_delete_paint(auth_client, other_client, user, paint):
    ShelfPaint.objects.create(user=user, paint=paint)
    assert other_client.delete(f"{PAINTS}{paint.pk}/").status_code == 404
    assert auth_client.delete(f"{PAINTS}{paint.pk}/").status_code == 204
    assert auth_client.delete(f"{PAINTS}{paint.pk}/").status_code == 404


def test_paints_list_filters_and_isolation(auth_client, user, other_user, paint, paint2):
    from apps.catalog.models import PaintBrand, PaintRange

    vallejo = PaintBrand.objects.create(name="Vallejo")
    red = Paint.objects.create(
        range=PaintRange.objects.create(brand=vallejo, name="Model Color"), name="Flat Red", type="layer"
    )
    ShelfPaint.objects.create(user=user, paint=paint, status="owned")
    ShelfPaint.objects.create(user=user, paint=paint2, status="low")
    ShelfPaint.objects.create(user=user, paint=red, status="wanted")
    ShelfPaint.objects.create(user=other_user, paint=red, status="owned")

    assert auth_client.get(PAINTS).data["count"] == 3
    multi = results(auth_client.get(f"{PAINTS}?status=owned,low"))
    assert {e["paint"]["name"] for e in multi} == {"Macragge Blue", "Abaddon Black"}
    assert auth_client.get(f"{PAINTS}?brand={vallejo.pk}").data["count"] == 1
    assert auth_client.get(f"{PAINTS}?type=layer").data["count"] == 1
    assert auth_client.get(f"{PAINTS}?search=flat").data["count"] == 1
    assert auth_client.get(f"{PAINTS}?search=citadel").data["count"] == 2


def test_shopping_list(auth_client, user, paint, paint2):
    ShelfPaint.objects.create(user=user, paint=paint, status="owned")
    ShelfPaint.objects.create(user=user, paint=paint2, status="wanted")
    data = auth_client.get("/api/shelf/shopping-list/").data
    assert [e["paint"]["name"] for e in data["results"]] == ["Abaddon Black"]


def test_shopping_list_forbidden_without_feature(auth_client, monkeypatch):
    monkeypatch.setattr("apps.shelf.views.has_feature", lambda user, feature: False)
    response = auth_client.get("/api/shelf/shopping-list/")
    assert response.status_code == 403
    assert response.data["detail"] == "Lista zakupów jest dostępna w planie Pro."


def test_summary(auth_client, user, other_user, paint, paint2, catalog_tool, miniature):
    ShelfPaint.objects.create(user=user, paint=paint, status="owned")
    ShelfPaint.objects.create(user=user, paint=paint2, status="low")
    ShelfTool.objects.create(user=user, tool=catalog_tool, quantity=3)
    ShelfMiniature.objects.create(user=user, miniature=miniature, quantity=10, status="primed")
    ShelfMiniature.objects.create(user=user, miniature=miniature, quantity=5, status="painted")
    ShelfMiniature.objects.create(user=user, miniature=miniature, quantity=2, status="painted")
    ShelfMiniature.objects.create(user=other_user, miniature=miniature, quantity=100, status="painted")
    assert auth_client.get("/api/shelf/summary/").data == {
        "paints": {"owned": 1, "low": 1, "wanted": 0},
        "tools": 1,
        "miniatures": {"unpainted": 0, "primed": 10, "in_progress": 0, "painted": 7, "total": 17},
    }


def test_summary_empty(auth_client):
    data = auth_client.get("/api/shelf/summary/").data
    assert data["paints"] == {"owned": 0, "low": 0, "wanted": 0}
    assert data["miniatures"]["total"] == 0 and data["tools"] == 0


# --- narzędzia -----------------------------------------------------------------------


def test_shelf_tool_create_duplicate_and_nested_read(auth_client, user, catalog_tool):
    response = auth_client.post(
        "/api/shelf/tools/", {"tool": catalog_tool.pk, "quantity": 2, "note": "ulubiony"}, format="json"
    )
    assert response.status_code == 201
    assert response.data["tool"]["name"] == "Pędzel rozmiar 2" and response.data["quantity"] == 2
    dup = auth_client.post("/api/shelf/tools/", {"tool": catalog_tool.pk}, format="json")
    assert dup.status_code == 400
    assert "To narzędzie jest już na półce." in str(dup.data["tool"])


def test_shelf_tool_invisible_tool_rejected(auth_client, other_user):
    foreign = Tool.objects.create(name="Cudze", owner=other_user)
    assert auth_client.post("/api/shelf/tools/", {"tool": foreign.pk}, format="json").status_code == 400


def test_shelf_tool_own_custom_allowed(auth_client, user):
    own = Tool.objects.create(name="Moje", owner=user)
    assert auth_client.post("/api/shelf/tools/", {"tool": own.pk}, format="json").status_code == 201


def test_shelf_tool_patch_delete_isolation_filter(auth_client, other_client, user, catalog_tool):
    other_tool = Tool.objects.create(name="Gąbka", category="sponge")
    row = ShelfTool.objects.create(user=user, tool=catalog_tool)
    ShelfTool.objects.create(user=user, tool=other_tool)
    url = f"/api/shelf/tools/{row.pk}/"

    patched = auth_client.patch(url, {"quantity": 5, "note": "x", "tool": other_tool.pk}, format="json")
    assert patched.status_code == 200 and patched.data["quantity"] == 5
    assert patched.data["tool"]["id"] == catalog_tool.pk  # narzędzia nie zmieniamy
    assert auth_client.patch(url, {"quantity": 100}, format="json").status_code == 400
    assert [r["tool"]["name"] for r in results(auth_client.get("/api/shelf/tools/?category=sponge"))] == ["Gąbka"]
    assert auth_client.get("/api/shelf/tools/?search=pędzel").data["count"] == 1

    assert other_client.get(url).status_code == 404
    assert other_client.patch(url, {"quantity": 2}, format="json").status_code == 404
    assert other_client.delete(url).status_code == 404
    assert auth_client.delete(url).status_code == 204


# --- figurki -------------------------------------------------------------------------


def test_shelf_miniature_create_with_own_and_catalog(auth_client, user, miniature):
    own = Miniature.objects.create(name="Smok", owner=user)
    first = auth_client.post(
        "/api/shelf/miniatures/", {"miniature": miniature.pk, "quantity": 10, "status": "primed"}, format="json"
    )
    assert first.status_code == 201
    assert first.data["miniature"]["name"] == "Intercessor" and first.data["miniature"]["is_custom"] is False
    second = auth_client.post("/api/shelf/miniatures/", {"miniature": own.pk}, format="json")
    assert second.status_code == 201
    assert second.data["status"] == "unpainted" and second.data["miniature"]["is_custom"] is True
    # bez unikalności
    assert auth_client.post("/api/shelf/miniatures/", {"miniature": own.pk}, format="json").status_code == 201


def test_shelf_miniature_other_users_own_rejected(auth_client, other_user):
    foreign = Miniature.objects.create(name="Cudza", owner=other_user)
    assert auth_client.post("/api/shelf/miniatures/", {"miniature": foreign.pk}, format="json").status_code == 400


def test_shelf_miniature_filters_patch_isolation(auth_client, other_client, user, miniature):
    kind = MiniatureKind.objects.get(name="Ork")
    ork = Miniature.objects.create(name="Boy", kind=kind)
    ShelfMiniature.objects.create(user=user, miniature=miniature, status="primed")
    row = ShelfMiniature.objects.create(user=user, miniature=ork, quantity=3, status="painted")
    base = "/api/shelf/miniatures/"

    assert auth_client.get(base).data["count"] == 2
    assert [r["miniature"]["name"] for r in results(auth_client.get(f"{base}?status=painted"))] == ["Boy"]
    assert [r["miniature"]["name"] for r in results(auth_client.get(f"{base}?kind={kind.pk}"))] == ["Boy"]
    assert auth_client.get(f"{base}?search=inter").data["count"] == 1

    url = f"{base}{row.pk}/"
    patched = auth_client.patch(url, {"quantity": 4, "status": "in_progress"}, format="json")
    assert patched.status_code == 200 and patched.data["quantity"] == 4 and patched.data["status"] == "in_progress"
    assert auth_client.patch(url, {"quantity": 1000}, format="json").status_code == 400
    assert other_client.get(url).status_code == 404
    assert other_client.delete(url).status_code == 404
    assert auth_client.delete(url).status_code == 204
