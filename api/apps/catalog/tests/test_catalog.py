import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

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
