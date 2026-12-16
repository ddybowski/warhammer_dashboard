import pytest
from django.core.management import call_command

from apps.accounts.models import User
from apps.catalog.models import Miniature, Paint, Tool
from apps.projects.models import Project
from apps.shelf.models import ShelfMiniature, ShelfPaint, ShelfTool

pytestmark = pytest.mark.django_db


def test_seed_dev_is_idempotent():
    call_command("seed_dev")
    call_command("seed_dev")

    assert User.objects.filter(email="tester@example.com").count() == 1
    tester = User.objects.get(email="tester@example.com")
    assert tester.is_email_verified
    assert tester.check_password("Malowanie123!")
    assert Project.objects.filter(owner=tester, name="Skaven Clanrat").count() == 1
    project = Project.objects.get(owner=tester)
    assert project.quantity == 3
    assert project.figures.count() == 3
    kaptur = project.stages.get(name="Kaptur")
    assert [s.title for s in kaptur.steps.all()] == ["Czerwona baza", "Cieniowanie", "Rozjaśnienie krawędzi"]
    assert [s.done_figures.count() for s in kaptur.steps.all()] == [3, 2, 0]
    assert [s.is_done for s in kaptur.steps.all()] == [True, False, False]
    assert [s.name for s in project.stages.all()] == ["Kaptur", "Pancerz"]
    assert project.stages.get(name="Kaptur").steps.count() == 3
    assert Miniature.objects.filter(name="Clanrat").count() == 1
    assert Tool.objects.filter(name="Aerograf", owner=None).count() == 1
    assert Paint.objects.exists()
    assert Miniature.objects.get(name="Intercessor").kind.name == "Rycerz"
    assert Miniature.objects.filter(name="Smok z drukarki 3D", owner=tester).count() == 1
    assert ShelfPaint.objects.filter(user=tester).count() == 9
    assert ShelfPaint.objects.filter(user=tester, status="low").count() == 2
    assert ShelfTool.objects.filter(user=tester).count() == 3
    assert ShelfMiniature.objects.filter(user=tester).count() == 2
