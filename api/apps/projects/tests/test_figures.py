import importlib

import pytest
from django.apps import apps as django_apps
from rest_framework.test import APIClient

from apps.catalog.models import Miniature
from apps.projects import services
from apps.projects.models import Project, ProjectFigure, Stage, Step

pytestmark = pytest.mark.django_db


@pytest.fixture
def project(user, miniature):
    project = Project.objects.create(owner=user, name="Moi Marines", miniature=miniature)
    services.add_figures(project, ["A", "B", "C"])
    return project


@pytest.fixture
def public_project(other_user, miniature):
    project = Project.objects.create(
        owner=other_user, name="Publiczny", miniature=miniature, visibility=Project.Visibility.PUBLIC
    )
    services.add_figures(project, ["X"])
    return project


@pytest.fixture
def stage(project):
    return Stage.objects.create(project=project, name="Kaptur", order=1)


def new_step(stage, **kwargs):
    return Step.objects.create(stage=stage, order=Step.objects.filter(stage=stage).count() + 1, **kwargs)


# --- tworzenie projektu --------------------------------------------------------------


def test_create_default_creates_one_figure(auth_client, miniature):
    data = auth_client.post("/api/projects/", {"name": "x", "miniature": miniature.pk}, format="json").data
    assert data["quantity"] == 1
    assert [f["name"] for f in data["figures"]] == ["Figurka 1"]
    assert data["figures_progress"] == {"painted": 0, "total": 1}


def test_create_with_quantity_makes_numbered_figures(auth_client, miniature):
    data = auth_client.post(
        "/api/projects/", {"name": "x", "miniature": miniature.pk, "quantity": 3}, format="json"
    ).data
    assert [f["name"] for f in data["figures"]] == ["Figurka 1", "Figurka 2", "Figurka 3"]
    assert data["quantity"] == 3


def test_create_with_figures_list(auth_client, miniature):
    payload = {
        "name": "x",
        "miniature": miniature.pk,
        "quantity": 9,
        "figures": [{"name": "Boss"}, {"name": "Sidekick"}],
    }
    data = auth_client.post("/api/projects/", payload, format="json").data
    assert [f["name"] for f in data["figures"]] == ["Boss", "Sidekick"]
    assert data["quantity"] == 2


def test_create_with_empty_figures_list_is_400(auth_client, miniature):
    payload = {"name": "x", "miniature": miniature.pk, "figures": []}
    assert auth_client.post("/api/projects/", payload, format="json").status_code == 400


def test_own_custom_miniature_allowed(auth_client, user):
    own = Miniature.objects.create(name="Smok 3D", owner=user)
    response = auth_client.post("/api/projects/", {"name": "x", "miniature": own.pk}, format="json")
    assert response.status_code == 201, response.data


def test_foreign_private_miniature_rejected(auth_client, other_user):
    foreign = Miniature.objects.create(name="Cudzy", owner=other_user)
    response = auth_client.post("/api/projects/", {"name": "x", "miniature": foreign.pk}, format="json")
    assert response.status_code == 400
    assert "miniature" in response.data


# --- quantity <-> figury -------------------------------------------------------------


def test_patch_quantity_adds_and_removes_last_figures(auth_client, project):
    url = f"/api/projects/{project.pk}/"
    data = auth_client.patch(url, {"quantity": 5}, format="json").data
    assert [f["name"] for f in data["figures"]] == ["A", "B", "C", "Figurka 4", "Figurka 5"]
    data = auth_client.patch(url, {"quantity": 2}, format="json").data
    assert [f["name"] for f in data["figures"]] == ["A", "B"]
    assert data["quantity"] == 2
    project.refresh_from_db()
    assert project.quantity == 2


def test_figure_endpoints_update_quantity(auth_client, project):
    created = auth_client.post(f"/api/projects/{project.pk}/figures/", {"name": "D"}, format="json")
    assert created.status_code == 201, created.data
    assert created.data["order"] == 4 and created.data["is_painted"] is False
    project.refresh_from_db()
    assert project.quantity == 4
    assert auth_client.delete(f"/api/project-figures/{created.data['id']}/").status_code == 204
    project.refresh_from_db()
    assert project.quantity == 3


def test_post_figure_default_name_and_photo(auth_client, project, png_file):
    response = auth_client.post(f"/api/projects/{project.pk}/figures/", {"photo": png_file()}, format="multipart")
    assert response.status_code == 201, response.data
    assert response.data["name"] == "Figurka 4" and response.data["photo"]


def test_post_figure_with_override(auth_client, project):
    response = auth_client.post(
        f"/api/projects/{project.pk}/figures/", {"name": "Herszt", "is_painted_override": True}, format="json"
    )
    assert response.status_code == 201, response.data
    assert response.data["is_painted_override"] is True and response.data["is_painted"] is True


def test_figures_list_and_reorder(auth_client, project):
    url = f"/api/projects/{project.pk}/figures/"
    figures = auth_client.get(url).data
    assert [f["name"] for f in figures] == ["A", "B", "C"]
    ids = [f["id"] for f in figures]
    reordered = auth_client.post(f"{url}reorder/", {"ids": ids[::-1]}, format="json")
    assert reordered.status_code == 200
    assert [f["name"] for f in reordered.data] == ["C", "B", "A"]
    assert auth_client.post(f"{url}reorder/", {"ids": ids[:2]}, format="json").status_code == 400


def test_patch_figure_name_and_override(auth_client, project):
    figure = project.figures.first()
    data = auth_client.patch(
        f"/api/project-figures/{figure.pk}/", {"name": "Nowa", "is_painted_override": True}, format="json"
    ).data
    assert data["name"] == "Nowa" and data["is_painted"] is True
    data = auth_client.patch(f"/api/project-figures/{figure.pk}/", {"is_painted_override": None}, format="json").data
    assert data["is_painted"] is False


def test_delete_last_figure_is_400(auth_client, public_project, miniature, user):
    own = Project.objects.create(owner=user, name="Jedna", miniature=miniature)
    (figure,) = services.add_figures(own, ["Jedyna"])
    response = auth_client.delete(f"/api/project-figures/{figure.pk}/")
    assert response.status_code == 400
    assert "co najmniej jedną figurkę" in str(response.data)
    assert ProjectFigure.objects.filter(pk=figure.pk).exists()


# --- uprawnienia ---------------------------------------------------------------------


def test_figures_permissions(auth_client, other_client, project, public_project):
    api_client = APIClient()
    url = f"/api/projects/{project.pk}/figures/"
    assert api_client.get(url).status_code == 401
    assert api_client.post(url, {}, format="json").status_code == 401
    assert other_client.get(url).status_code == 404  # cudzy prywatny
    assert other_client.post(url, {}, format="json").status_code == 404
    public_url = f"/api/projects/{public_project.pk}/figures/"
    assert auth_client.get(public_url).status_code == 200  # cudzy publiczny: odczyt
    assert auth_client.post(public_url, {}, format="json").status_code == 403
    assert auth_client.post(f"{public_url}reorder/", {"ids": []}, format="json").status_code == 403


def test_project_figure_endpoints_of_other_user_are_404(auth_client, other_client, project, public_project):
    figure = project.figures.first()
    assert other_client.patch(f"/api/project-figures/{figure.pk}/", {"name": "x"}, format="json").status_code == 404
    assert other_client.delete(f"/api/project-figures/{figure.pk}/").status_code == 404
    foreign = public_project.figures.first()
    assert auth_client.patch(f"/api/project-figures/{foreign.pk}/", {"name": "x"}, format="json").status_code == 404


def test_project_figure_unauthenticated_is_401(project):
    api_client = APIClient()
    figure = project.figures.first()
    assert api_client.patch(f"/api/project-figures/{figure.pk}/", {"name": "x"}, format="json").status_code == 401


# --- odhaczanie kroków ---------------------------------------------------------------


def test_figures_done_sets_exactly_and_derives_is_done(auth_client, project, stage):
    step = new_step(stage)
    ids = list(project.figures.values_list("pk", flat=True))
    url = f"/api/steps/{step.pk}/figures-done/"
    data = auth_client.put(url, {"figure_ids": ids[:2]}, format="json").data
    assert sorted(data["done_figures"]) == sorted(ids[:2])
    assert data["is_done"] is False and data["done_at"] is None
    data = auth_client.put(url, {"figure_ids": ids}, format="json").data
    assert data["is_done"] is True and data["done_at"] is not None
    data = auth_client.put(url, {"figure_ids": ids[:1]}, format="json").data
    assert data["is_done"] is False and data["done_at"] is None


def test_figures_done_foreign_figure_is_400(auth_client, project, stage, public_project):
    step = new_step(stage)
    foreign = public_project.figures.first()
    response = auth_client.put(f"/api/steps/{step.pk}/figures-done/", {"figure_ids": [foreign.pk]}, format="json")
    assert response.status_code == 400
    assert step.done_figures.count() == 0


def test_figures_done_other_users_step_is_404(other_client, stage):
    step = new_step(stage)
    assert other_client.put(f"/api/steps/{step.pk}/figures-done/", {"figure_ids": []}, format="json").status_code == 404


def test_adding_figure_undones_steps_and_removing_can_complete(auth_client, project, stage):
    step = new_step(stage)
    services.set_step_done_all(step, True)
    step.refresh_from_db()
    assert step.is_done

    created = auth_client.post(f"/api/projects/{project.pk}/figures/", {"name": "D"}, format="json").data
    step.refresh_from_db()
    assert step.is_done is False and step.done_at is None

    auth_client.delete(f"/api/project-figures/{created['id']}/")
    step.refresh_from_db()
    assert step.is_done is True and step.done_at is not None

    # usunięcie jedynej nieodhaczonej figurki dopełnia krok
    first = project.figures.first()
    services.set_step_done_figures(step, project.figures.exclude(pk=first.pk))
    step.refresh_from_db()
    assert step.is_done is False
    auth_client.delete(f"/api/project-figures/{first.pk}/")
    step.refresh_from_db()
    assert step.is_done is True


def test_patch_is_done_marks_all_and_clears(auth_client, project, stage):
    step = new_step(stage)
    url = f"/api/steps/{step.pk}/"
    data = auth_client.patch(url, {"is_done": True}, format="json").data
    assert data["is_done"] is True and len(data["done_figures"]) == 3 and data["done_at"] is not None
    data = auth_client.patch(url, {"is_done": False}, format="json").data
    assert data["is_done"] is False and data["done_figures"] == [] and data["done_at"] is None


def test_patch_other_fields_keeps_partial_done(auth_client, project, stage):
    step = new_step(stage)
    services.set_step_done_figures(step, project.figures.all()[:1])
    data = auth_client.patch(f"/api/steps/{step.pk}/", {"title": "Baza", "is_done": False}, format="json").data
    assert data["title"] == "Baza" and len(data["done_figures"]) == 1


def test_create_step_with_title_and_is_done(auth_client, project, stage):
    data = auth_client.post(f"/api/stages/{stage.pk}/steps/", {"title": "Wash", "is_done": True}, format="json").data
    assert data["title"] == "Wash" and data["is_done"] is True and len(data["done_figures"]) == 3


# --- is_painted / figures_progress ----------------------------------------------------


def test_is_painted_and_progress(auth_client, project, stage):
    s1, s2 = new_step(stage), new_step(stage)
    a, b, c = project.figures.all()
    services.set_step_done_figures(s1, [a, b])
    services.set_step_done_figures(s2, [a])
    detail = auth_client.get(f"/api/projects/{project.pk}/").data
    painted = {f["name"]: f["is_painted"] for f in detail["figures"]}
    assert painted == {"A": True, "B": False, "C": False}
    assert detail["figures_progress"] == {"painted": 1, "total": 3}

    # nadpisanie wygrywa w obie strony
    ProjectFigure.objects.filter(pk=c.pk).update(is_painted_override=True)
    ProjectFigure.objects.filter(pk=a.pk).update(is_painted_override=False)
    detail = auth_client.get(f"/api/projects/{project.pk}/").data
    painted = {f["name"]: f["is_painted"] for f in detail["figures"]}
    assert painted == {"A": False, "B": False, "C": True}
    listed = auth_client.get("/api/projects/").data["results"][0]
    assert listed["figures_progress"] == {"painted": 1, "total": 3}


def test_project_without_steps_has_no_auto_painted(auth_client, project):
    assert auth_client.get(f"/api/projects/{project.pk}/").data["figures_progress"]["painted"] == 0


def test_detail_query_count_does_not_grow_with_figures(auth_client, project, stage, django_assert_max_num_queries):
    for _ in range(3):
        new_step(stage)
    url = f"/api/projects/{project.pk}/"
    auth_client.get(url)
    services.add_figures(project, [f"N{i}" for i in range(10)])
    with django_assert_max_num_queries(20):
        assert auth_client.get(url).status_code == 200


# --- kopiowanie ----------------------------------------------------------------------


def test_copy_copies_figures_and_titles_without_marks(auth_client, project, stage, other_client):
    step = new_step(stage, title="Baza")
    services.set_step_done_all(step, True)
    ProjectFigure.objects.filter(pk=project.figures.first().pk).update(is_painted_override=True)
    data = auth_client.post(f"/api/projects/{project.pk}/copy/", {}, format="json").data
    assert [f["name"] for f in data["figures"]] == ["A", "B", "C"]
    assert [f["order"] for f in data["figures"]] == [1, 2, 3]
    assert all(f["is_painted_override"] is None and not f["photo"] for f in data["figures"])
    assert data["quantity"] == 3
    new_step_data = data["stages"][0]["steps"][0]
    assert new_step_data["title"] == "Baza" and new_step_data["done_figures"] == [] and not new_step_data["is_done"]


# --- migracja danych -----------------------------------------------------------------


def test_backfill_migration_function(user, miniature):
    module = importlib.import_module("apps.projects.migrations.0003_backfill_project_figures")
    legacy = Project.objects.create(owner=user, name="Stary", miniature=miniature, quantity=3)
    stage = Stage.objects.create(project=legacy, name="E")
    done = Step.objects.create(stage=stage, is_done=True)
    todo = Step.objects.create(stage=stage, is_done=False)

    module.create_figures(django_apps, None)
    module.create_figures(django_apps, None)  # idempotentne

    assert [f.name for f in legacy.figures.all()] == ["Figurka 1", "Figurka 2", "Figurka 3"]
    assert done.done_figures.count() == 3 and todo.done_figures.count() == 0

    module.delete_figures(django_apps, None)
    assert not ProjectFigure.objects.exists()
