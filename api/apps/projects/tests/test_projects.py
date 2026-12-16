from datetime import date

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.catalog.admin import link_projects_to_miniature
from apps.catalog.models import MiniatureRequest, Tool
from apps.projects import services
from apps.projects.models import Project, ProjectPhoto, Stage, Step

pytestmark = pytest.mark.django_db


def results(response):
    return response.data["results"]


@pytest.fixture
def project(user, miniature):
    project = Project.objects.create(owner=user, name="Moi Marines", miniature=miniature)
    services.add_figures(project, ["Figurka 1"])
    return project


@pytest.fixture
def public_project(other_user, miniature):
    project = Project.objects.create(
        owner=other_user, name="Publiczny Ork", miniature=miniature, visibility=Project.Visibility.PUBLIC
    )
    services.add_figures(project, ["Figurka 1"])
    return project


def make_step(client, stage_id, **payload):
    response = client.post(f"/api/stages/{stage_id}/steps/", payload, format="json")
    assert response.status_code == 201, response.data
    return response.data


# --- tworzenie / walidacja -----------------------------------------------------------


def test_unauthenticated_create_is_401(api_client):
    assert api_client.post("/api/projects/", {"name": "x"}, format="json").status_code == 401


def test_create_with_catalog_miniature(auth_client, user, miniature):
    response = auth_client.post("/api/projects/", {"name": "Moi Marines", "miniature": miniature.pk}, format="json")
    assert response.status_code == 201, response.data
    assert response.data["miniature"]["id"] == miniature.pk
    assert response.data["miniature_name"] == "Intercessor"
    assert response.data["is_owner"] is True
    assert Project.objects.get(pk=response.data["id"]).owner == user


def test_create_with_custom_name_and_catalog_request(auth_client, user):
    response = auth_client.post(
        "/api/projects/",
        {"name": "Ork", "custom_miniature_name": "Wielki Ork", "request_catalog_addition": True},
        format="json",
    )
    assert response.status_code == 201, response.data
    project = Project.objects.get(pk=response.data["id"])
    assert project.miniature_request is not None
    assert project.miniature_request.name == "Wielki Ork"
    assert project.miniature_request.user == user
    assert MiniatureRequest.objects.count() == 1


def test_create_requires_miniature_or_custom_name(auth_client, miniature):
    assert auth_client.post("/api/projects/", {"name": "x"}, format="json").status_code == 400
    both = {"name": "x", "miniature": miniature.pk, "custom_miniature_name": "Coś"}
    assert auth_client.post("/api/projects/", both, format="json").status_code == 400


def test_status_sets_dates(auth_client, miniature):
    base = {"name": "x", "miniature": miniature.pk}
    started = auth_client.post("/api/projects/", {**base, "status": "in_progress"}, format="json").data
    assert started["started_at"] is not None and started["finished_at"] is None
    done = auth_client.post("/api/projects/", {**base, "status": "completed"}, format="json").data
    assert done["started_at"] is not None and done["finished_at"] is not None


def test_finished_before_started_is_400(auth_client, miniature):
    payload = {"name": "x", "miniature": miniature.pk, "started_at": "2024-05-10", "finished_at": "2024-05-01"}
    response = auth_client.post("/api/projects/", payload, format="json")
    assert response.status_code == 400
    assert "finished_at" in response.data


def test_tools_from_other_users_custom_tool_rejected(auth_client, other_user, miniature, catalog_tool):
    foreign = Tool.objects.create(name="Cudzy", owner=other_user)
    base = {"name": "x", "miniature": miniature.pk}
    assert auth_client.post("/api/projects/", {**base, "tools": [foreign.pk]}, format="json").status_code == 400
    ok = auth_client.post("/api/projects/", {**base, "tools": [catalog_tool.pk]}, format="json")
    assert ok.status_code == 201
    assert [t["id"] for t in ok.data["tools"]] == [catalog_tool.pk]


def test_update_project_responds_with_detail(auth_client, project):
    response = auth_client.patch(f"/api/projects/{project.pk}/", {"name": "Nowa nazwa"}, format="json")
    assert response.status_code == 200
    assert response.data["name"] == "Nowa nazwa"
    assert "stages" in response.data


# --- listy i widoczność --------------------------------------------------------------


def test_list_only_mine_and_scope_public(auth_client, project, other_user, public_project, miniature):
    Project.objects.create(owner=other_user, name="Prywatny Ork", miniature=miniature)
    mine = results(auth_client.get("/api/projects/"))
    assert [p["name"] for p in mine] == ["Moi Marines"]
    public = results(auth_client.get("/api/projects/?scope=public"))
    assert [p["name"] for p in public] == ["Publiczny Ork"]


def test_list_filters_and_search(auth_client, user, miniature):
    Project.objects.create(owner=user, name="A", miniature=miniature, status="completed")
    Project.objects.create(owner=user, name="B", custom_miniature_name="Smok")
    assert len(results(auth_client.get("/api/projects/?status=completed"))) == 1
    assert [p["name"] for p in results(auth_client.get("/api/projects/?search=smok"))] == ["B"]
    assert [p["name"] for p in results(auth_client.get("/api/projects/?search=intercessor"))] == ["A"]


def test_retrieve_other_private_is_404_public_is_ok(auth_client, other_user, miniature, public_project):
    private = Project.objects.create(owner=other_user, name="Sekret", miniature=miniature)
    assert auth_client.get(f"/api/projects/{private.pk}/").status_code == 404
    response = auth_client.get(f"/api/projects/{public_project.pk}/")
    assert response.status_code == 200
    assert response.data["is_owner"] is False


def test_other_user_cannot_modify_public_project(auth_client, public_project):
    url = f"/api/projects/{public_project.pk}/"
    assert auth_client.patch(url, {"name": "hack"}, format="json").status_code == 403
    assert auth_client.delete(url).status_code == 403
    assert auth_client.post(f"{url}stages/", {"name": "x"}, format="json").status_code == 403
    assert auth_client.post(f"{url}photos/").status_code == 403


# --- etapy i kroki -------------------------------------------------------------------


def test_stages_create_and_reorder(auth_client, project):
    url = f"/api/projects/{project.pk}/stages/"
    first = auth_client.post(url, {"name": "Kaptur"}, format="json")
    second = auth_client.post(url, {"name": "Pancerz"}, format="json")
    assert first.status_code == 201 and (first.data["order"], second.data["order"]) == (1, 2)

    ids = [first.data["id"], second.data["id"]]
    response = auth_client.post(f"{url}reorder/", {"ids": ids[::-1]}, format="json")
    assert response.status_code == 200
    assert [s["name"] for s in response.data] == ["Pancerz", "Kaptur"]
    assert [s["order"] for s in response.data] == [1, 2]

    assert auth_client.post(f"{url}reorder/", {"ids": ids[:1]}, format="json").status_code == 400
    assert auth_client.post(f"{url}reorder/", {"ids": ids + [999999]}, format="json").status_code == 400
    assert auth_client.post(f"{url}reorder/", {"ids": [ids[0], ids[0]]}, format="json").status_code == 400


def test_stage_other_users_is_404(other_client, project):
    stage = Stage.objects.create(project=project, name="Kaptur")
    assert other_client.get(f"/api/stages/{stage.pk}/").status_code == 404
    assert other_client.delete(f"/api/stages/{stage.pk}/").status_code == 404


def test_stage_update_and_delete(auth_client, project):
    stage = Stage.objects.create(project=project, name="Kaptur")
    assert auth_client.patch(f"/api/stages/{stage.pk}/", {"name": "Hełm"}, format="json").data["name"] == "Hełm"
    assert auth_client.delete(f"/api/stages/{stage.pk}/").status_code == 204


def test_step_create_with_paints_technique_tools(auth_client, project, paint, paint2, technique, catalog_tool):
    stage = Stage.objects.create(project=project, name="Kaptur")
    step = make_step(
        auth_client,
        stage.pk,
        technique=technique.pk,
        note="Cienko",
        paints=[{"paint": paint.pk, "note": "1:1"}, {"paint": paint2.pk}],
        tools=[catalog_tool.pk],
    )
    assert step["order"] == 1
    paints = [(p["paint"]["name"], p["note"]) for p in step["paints"]]
    assert paints == [("Macragge Blue", "1:1"), ("Abaddon Black", "")]
    assert step["technique"]["name"] == "Baza"
    assert [t["id"] for t in step["tools"]] == [catalog_tool.pk]
    assert make_step(auth_client, stage.pk)["order"] == 2


def test_step_toggle_is_done(auth_client, project):
    stage = Stage.objects.create(project=project, name="Kaptur")
    step = make_step(auth_client, stage.pk)
    url = f"/api/steps/{step['id']}/"
    done = auth_client.patch(url, {"is_done": True}, format="json")
    assert done.status_code == 200 and done.data["is_done"] is True and done.data["done_at"] is not None
    undone = auth_client.patch(url, {"is_done": False}, format="json")
    assert undone.data["is_done"] is False and undone.data["done_at"] is None


def test_step_update_replaces_paints(auth_client, project, paint, paint2):
    stage = Stage.objects.create(project=project, name="Kaptur")
    step = make_step(auth_client, stage.pk, paints=[{"paint": paint.pk}])
    response = auth_client.patch(f"/api/steps/{step['id']}/", {"paints": [{"paint": paint2.pk}]}, format="json")
    assert [p["paint"]["id"] for p in response.data["paints"]] == [paint2.pk]


def test_progress_in_list(auth_client, project):
    stage = Stage.objects.create(project=project, name="Kaptur")
    make_step(auth_client, stage.pk, is_done=True)
    make_step(auth_client, stage.pk)
    make_step(auth_client, stage.pk)
    assert results(auth_client.get("/api/projects/"))[0]["progress"] == {"done": 1, "total": 3}


def test_steps_reorder(auth_client, project):
    stage = Stage.objects.create(project=project, name="Kaptur")
    ids = [make_step(auth_client, stage.pk, note=n)["id"] for n in ("a", "b", "c")]
    url = f"/api/stages/{stage.pk}/steps/reorder/"
    response = auth_client.post(url, {"ids": [ids[2], ids[0], ids[1]]}, format="json")
    assert [s["note"] for s in response.data] == ["c", "a", "b"]
    assert auth_client.post(url, {"ids": ids[:2]}, format="json").status_code == 400


def test_step_other_users_is_404(other_client, project):
    step = Step.objects.create(stage=Stage.objects.create(project=project, name="K"))
    assert other_client.patch(f"/api/steps/{step.pk}/", {"note": "x"}, format="json").status_code == 404


# --- zdjęcia -------------------------------------------------------------------------


def test_project_photo_cover_rules(auth_client, project, png_file):
    url = f"/api/projects/{project.pk}/photos/"
    first = auth_client.post(url, {"image": png_file("1.png")}, format="multipart")
    assert first.status_code == 201, first.data
    assert first.data["is_cover"] is True
    second = auth_client.post(url, {"image": png_file("2.png")}, format="multipart")
    assert second.data["is_cover"] is False
    third = auth_client.post(url, {"image": png_file("3.png"), "is_cover": "true"}, format="multipart")
    assert third.data["is_cover"] is True
    assert list(ProjectPhoto.objects.filter(is_cover=True).values_list("pk", flat=True)) == [third.data["id"]]


def test_project_photo_patch_cover_and_delete_cover(auth_client, project, png_file):
    url = f"/api/projects/{project.pk}/photos/"
    ids = [auth_client.post(url, {"image": png_file(f"{i}.png")}, format="multipart").data["id"] for i in range(3)]

    response = auth_client.patch(f"/api/project-photos/{ids[1]}/", {"is_cover": True, "caption": "Hej"}, format="json")
    assert response.status_code == 200 and response.data["caption"] == "Hej"
    assert list(ProjectPhoto.objects.filter(is_cover=True).values_list("pk", flat=True)) == [ids[1]]

    assert auth_client.delete(f"/api/project-photos/{ids[1]}/").status_code == 204
    assert list(ProjectPhoto.objects.filter(is_cover=True).values_list("pk", flat=True)) == [ids[0]]


def test_project_photo_of_other_user_is_404(auth_client, other_client, project, png_file):
    photo_id = auth_client.post(f"/api/projects/{project.pk}/photos/", {"image": png_file()}, format="multipart").data[
        "id"
    ]
    assert other_client.delete(f"/api/project-photos/{photo_id}/").status_code == 404
    assert other_client.patch(f"/api/project-photos/{photo_id}/", {"caption": "x"}, format="json").status_code == 404


def test_project_cover_in_list_and_non_image_rejected(auth_client, project, png_file):
    url = f"/api/projects/{project.pk}/photos/"
    fake = SimpleUploadedFile("a.png", b"nie obrazek", content_type="image/png")
    bad = auth_client.post(url, {"image": fake}, format="multipart")
    assert bad.status_code == 400
    auth_client.post(url, {"image": png_file()}, format="multipart")
    assert results(auth_client.get("/api/projects/"))[0]["cover"].startswith("http")


def test_step_photo_upload_and_delete(auth_client, project, png_file):
    step = Step.objects.create(stage=Stage.objects.create(project=project, name="K"))
    response = auth_client.post(f"/api/steps/{step.pk}/photos/", {"image": png_file()}, format="multipart")
    assert response.status_code == 201, response.data
    assert auth_client.delete(f"/api/step-photos/{response.data['id']}/").status_code == 204
    assert step.photos.count() == 0


# --- kopiowanie ----------------------------------------------------------------------


def build_full_project(client, project, paint, paint2, technique, tool):
    stage = client.post(f"/api/projects/{project.pk}/stages/", {"name": "Kaptur"}, format="json").data
    step = make_step(
        client,
        stage["id"],
        technique=technique.pk,
        note="Warstwa 1",
        is_done=True,
        paints=[{"paint": paint.pk, "note": "1:1"}, {"paint": paint2.pk}],
        tools=[tool.pk],
    )
    return stage, step


def test_copy_own_project(auth_client, project, paint, paint2, technique, catalog_tool, png_file):
    project.status = "completed"
    project.started_at = date(2024, 1, 1)
    project.visibility = "public"
    project.description = "Opis"
    project.save()
    project.tools.add(catalog_tool)
    build_full_project(auth_client, project, paint, paint2, technique, catalog_tool)
    auth_client.post(f"/api/projects/{project.pk}/photos/", {"image": png_file()}, format="multipart")

    response = auth_client.post(f"/api/projects/{project.pk}/copy/", {}, format="json")
    assert response.status_code == 201, response.data
    data = response.data
    assert data["id"] != project.pk
    assert data["name"] == "Moi Marines (kopia)"
    assert data["status"] == "planned" and data["visibility"] == "private"
    assert data["started_at"] is None and data["finished_at"] is None
    assert data["photos"] == [] and data["description"] == "Opis"
    assert data["copied_from"] == project.pk
    assert [t["id"] for t in data["tools"]] == [catalog_tool.pk]
    (stage,) = data["stages"]
    (step,) = stage["steps"]
    assert stage["name"] == "Kaptur" and step["note"] == "Warstwa 1"
    assert step["is_done"] is False and step["done_at"] is None and step["photos"] == []
    assert step["technique"]["id"] == technique.pk
    assert [(p["paint"]["id"], p["note"]) for p in step["paints"]] == [(paint.pk, "1:1"), (paint2.pk, "")]
    assert [t["id"] for t in step["tools"]] == [catalog_tool.pk]
    # oryginał bez zmian
    assert Step.objects.get(stage__project=project).is_done is True


def test_copy_with_custom_name(auth_client, project):
    response = auth_client.post(f"/api/projects/{project.pk}/copy/", {"name": "Wersja B"}, format="json")
    assert response.data["name"] == "Wersja B"


def test_copy_public_project_of_other_user(
    other_client, auth_client, user, other_user, public_project, paint, paint2, technique, catalog_tool
):
    foreign_tool = Tool.objects.create(name="Cudzy pędzel", owner=other_user)
    public_project.tools.add(foreign_tool, catalog_tool)
    stage, step = build_full_project(other_client, public_project, paint, paint2, technique, foreign_tool)

    response = auth_client.post(f"/api/projects/{public_project.pk}/copy/", {}, format="json")
    assert response.status_code == 201, response.data
    copy = Project.objects.get(pk=response.data["id"])
    assert copy.owner == user and copy.visibility == "private" and copy.copied_from == public_project
    assert list(copy.tools.all()) == [catalog_tool]
    assert Step.objects.get(stage__project=copy).tools.count() == 0
    assert response.data["is_owner"] is True


def test_copy_other_private_is_404(auth_client, other_user, miniature):
    private = Project.objects.create(owner=other_user, name="Sekret", miniature=miniature)
    assert auth_client.post(f"/api/projects/{private.pk}/copy/", {}, format="json").status_code == 404


# --- akceptacja zgłoszenia figurki w adminie -----------------------------------------


def test_admin_approve_links_projects(auth_client, miniature):
    created = auth_client.post(
        "/api/projects/",
        {"name": "Ork", "custom_miniature_name": "Wielki Ork", "request_catalog_addition": True},
        format="json",
    ).data
    project = Project.objects.get(pk=created["id"])
    request_obj = project.miniature_request
    request_obj.miniature = miniature
    request_obj.status = MiniatureRequest.Status.APPROVED
    request_obj.save()

    assert link_projects_to_miniature(request_obj) == 1
    project.refresh_from_db()
    assert project.miniature == miniature
    assert project.custom_miniature_name == ""
