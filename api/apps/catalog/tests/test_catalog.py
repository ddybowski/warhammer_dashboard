import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from rest_framework.test import APIClient

from apps.catalog.models import Paint, PaintBrand, PaintRange, Technique, Tool

pytestmark = pytest.mark.django_db


def results(response):
    return response.data["results"] if isinstance(response.data, dict) and "results" in response.data else response.data


def test_miniatures_list_and_search_anonymous(api_client, miniature):
    response = api_client.get("/api/catalog/miniatures/")
    assert response.status_code == 200
    assert response.data["count"] == 1
    assert api_client.get("/api/catalog/miniatures/?search=interc").data["count"] == 1
    assert api_client.get("/api/catalog/miniatures/?search=zzz").data["count"] == 0


def test_paints_search_and_filter_by_brand(api_client, paint):
    other_brand = PaintBrand.objects.create(name="Vallejo")
    other_range = PaintRange.objects.create(brand=other_brand, name="Model Color")
    Paint.objects.create(range=other_range, name="Flat Red", type="layer")

    assert api_client.get("/api/catalog/paints/").data["count"] == 2
    found = api_client.get("/api/catalog/paints/?search=macragge").data
    assert found["count"] == 1 and found["results"][0]["brand"] == "Citadel"
    by_brand = api_client.get(f"/api/catalog/paints/?brand={other_brand.pk}").data
    assert [p["name"] for p in by_brand["results"]] == ["Flat Red"]


def test_techniques_seeded(api_client):
    assert Technique.objects.count() >= 10
    response = api_client.get("/api/catalog/techniques/")
    assert response.status_code == 200
    assert len(results(response)) >= 10


def test_tools_list_shows_catalog_and_own_but_not_others(auth_client, other_user, user, catalog_tool):
    Tool.objects.create(name="Moje", owner=user)
    Tool.objects.create(name="Cudze", owner=other_user)
    names = {t["name"] for t in results(auth_client.get("/api/catalog/tools/"))}
    assert names == {"Pędzel rozmiar 2", "Moje"}


def test_create_custom_tool_sets_owner(auth_client, user):
    response = auth_client.post("/api/catalog/tools/", {"name": "Pędzel Kolinsky", "category": "brush"})
    assert response.status_code == 201
    assert response.data["is_custom"] is True
    assert Tool.objects.get(pk=response.data["id"]).owner == user


def test_create_tool_requires_auth(api_client):
    assert api_client.post("/api/catalog/tools/", {"name": "x"}).status_code == 401


def test_cannot_edit_catalog_tool_or_others_tool(auth_client, other_user, catalog_tool):
    assert auth_client.patch(f"/api/catalog/tools/{catalog_tool.pk}/", {"name": "x"}).status_code == 403
    foreign = Tool.objects.create(name="Cudze", owner=other_user)
    assert auth_client.patch(f"/api/catalog/tools/{foreign.pk}/", {"name": "x"}).status_code == 404


def test_miniature_request_create_and_list_only_mine(auth_client, other_client):
    response = auth_client.post("/api/catalog/miniature-requests/", {"name": "Wielki Ork"})
    assert response.status_code == 201
    assert response.data["status"] == "pending"
    other_client.post("/api/catalog/miniature-requests/", {"name": "Cudza figurka"})
    mine = results(auth_client.get("/api/catalog/miniature-requests/"))
    assert [r["name"] for r in mine] == ["Wielki Ork"]


CSV = "brand,range,name,type,hex\nCitadel,Base,Abaddon Black,base,#231F20\nVallejo,Model Color,Flat Red,layer,B22A24\n"


def test_import_paints_create_and_update_idempotent(tmp_path):
    file = tmp_path / "paints.csv"
    file.write_text(CSV, encoding="utf-8")
    call_command("import_paints", str(file))
    assert Paint.objects.count() == 2
    assert Paint.objects.get(name="Flat Red").hex_color == "#B22A24"

    file.write_text(CSV.replace("#231F20", "#000000"), encoding="utf-8")
    call_command("import_paints", str(file))
    assert Paint.objects.count() == 2
    assert Paint.objects.get(name="Abaddon Black").hex_color == "#000000"


def test_import_paints_semicolon_and_dry_run(tmp_path):
    file = tmp_path / "paints.csv"
    file.write_text(CSV.replace(",", ";"), encoding="utf-8")
    call_command("import_paints", str(file), "--dry-run")
    assert Paint.objects.count() == 0
    call_command("import_paints", str(file))
    assert Paint.objects.count() == 2


def test_import_paints_reports_bad_hex(tmp_path, capsys):
    file = tmp_path / "paints.csv"
    file.write_text(CSV + "Citadel,Base,Zly Kolor,base,#ZZZZZZ\n", encoding="utf-8")
    call_command("import_paints", str(file))
    captured = capsys.readouterr()
    assert "wiersz 4" in captured.err
    assert "błędy: 1" in captured.out
    assert Paint.objects.count() == 2


def test_import_paints_missing_file():
    with pytest.raises(CommandError):
        call_command("import_paints", "/nie/ma/takiego.csv")


# --- Półka, typy figurek, własne figurki -----------------------------------


def test_miniature_kinds_list_seeded(api_client):
    response = api_client.get("/api/catalog/miniature-kinds/")
    assert response.status_code == 200
    assert [k["name"] for k in response.data] == ["Rycerz", "Ork", "Nieumarły", "Potwór", "Inne"]


def test_paint_varnish_filter(api_client, paint):
    Paint.objects.create(range=paint.range, name="Matowy", type="varnish")
    found = api_client.get("/api/catalog/paints/?type=varnish").data
    assert [p["name"] for p in found["results"]] == ["Matowy"]


def test_paint_shelf_status_anonymous_null_and_auth_reflects(api_client, auth_client, user, paint):
    from apps.shelf.models import ShelfPaint

    assert api_client.get("/api/catalog/paints/").data["results"][0]["shelf_status"] is None
    assert auth_client.get("/api/catalog/paints/").data["results"][0]["shelf_status"] is None
    ShelfPaint.objects.create(user=user, paint=paint, status="low")
    assert auth_client.get("/api/catalog/paints/").data["results"][0]["shelf_status"] == "low"
    assert auth_client.get(f"/api/catalog/paints/{paint.pk}/").data["shelf_status"] == "low"


def test_create_own_miniature(auth_client, user):
    from apps.catalog.models import Miniature, MiniatureKind

    kind = MiniatureKind.objects.get(name="Potwór")
    response = auth_client.post("/api/catalog/miniatures/", {"name": "Smok 3D", "kind": kind.pk}, format="json")
    assert response.status_code == 201
    assert response.data["is_custom"] is True
    assert response.data["kind"] == {"id": kind.pk, "name": "Potwór"}
    assert Miniature.objects.get(pk=response.data["id"]).owner == user


def test_create_own_miniature_validation(auth_client, png_file):
    from apps.catalog.models import Faction, GameSystem

    system = GameSystem.objects.create(name="A")
    other = GameSystem.objects.create(name="B")
    faction = Faction.objects.create(game_system=other, name="F")
    bad = auth_client.post(
        "/api/catalog/miniatures/", {"name": "X", "game_system": system.pk, "faction": faction.pk}, format="json"
    )
    assert bad.status_code == 400 and "faction" in bad.data
    assert auth_client.post("/api/catalog/miniatures/", {"name": "x", "kind": 9999}, format="json").status_code == 400
    assert auth_client.post("/api/catalog/miniatures/", {}, format="json").status_code == 400
    with_image = auth_client.post("/api/catalog/miniatures/", {"name": "Z", "image": png_file()}, format="multipart")
    assert with_image.status_code == 201 and with_image.data["image"]
    assert APIClient().post("/api/catalog/miniatures/", {"name": "x"}, format="json").status_code == 401


def test_own_miniature_visibility_and_filters(auth_client, other_client, user, miniature):
    from apps.catalog.models import Miniature, MiniatureKind

    kind = MiniatureKind.objects.get(name="Ork")
    mine = Miniature.objects.create(name="Moja", owner=user, kind=kind)
    Miniature.objects.create(name="Cudza", owner=mine.owner.__class__.objects.get(email="ork@example.com"))

    names = {m["name"] for m in results(auth_client.get("/api/catalog/miniatures/"))}
    assert names == {"Intercessor", "Moja"}
    assert [m["name"] for m in results(auth_client.get("/api/catalog/miniatures/?source=mine"))] == ["Moja"]
    assert [m["name"] for m in results(auth_client.get("/api/catalog/miniatures/?source=catalog"))] == ["Intercessor"]
    assert [m["name"] for m in results(auth_client.get(f"/api/catalog/miniatures/?kind={kind.pk}"))] == ["Moja"]
    assert auth_client.get(f"/api/catalog/miniatures/{mine.pk}/").status_code == 200
    assert other_client.get(f"/api/catalog/miniatures/{mine.pk}/").status_code == 404
    assert "Moja" not in {m["name"] for m in results(other_client.get("/api/catalog/miniatures/"))}


def test_edit_own_miniature_and_forbid_catalog(auth_client, user, miniature):
    from apps.catalog.models import Miniature

    mine = Miniature.objects.create(name="Moja", owner=user)
    response = auth_client.patch(f"/api/catalog/miniatures/{mine.pk}/", {"name": "Nowa"}, format="json")
    assert response.status_code == 200 and response.data["name"] == "Nowa"
    forbidden = auth_client.patch(f"/api/catalog/miniatures/{miniature.pk}/", {"name": "x"}, format="json")
    assert forbidden.status_code == 403
    assert forbidden.data["detail"] == "Można edytować tylko własne figurki."
    assert auth_client.delete(f"/api/catalog/miniatures/{miniature.pk}/").status_code == 403


def test_delete_own_miniature_blocked_when_used(auth_client, user):
    from apps.catalog.models import Miniature
    from apps.shelf.models import ShelfMiniature

    unused = Miniature.objects.create(name="Wolna", owner=user)
    assert auth_client.delete(f"/api/catalog/miniatures/{unused.pk}/").status_code == 204

    used = Miniature.objects.create(name="Uzywana", owner=user)
    ShelfMiniature.objects.create(user=user, miniature=used)
    response = auth_client.delete(f"/api/catalog/miniatures/{used.pk}/")
    assert response.status_code == 400
    assert "nie można jej usunąć" in response.data["detail"]
    assert Miniature.objects.filter(pk=used.pk).exists()
