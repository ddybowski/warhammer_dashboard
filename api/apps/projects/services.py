"""Logika figurek projektu: liczba sztuk, odhaczanie kroków, „pomalowana”.

Cała synchronizacja `Project.quantity` i `Step.is_done`/`done_at` jest tutaj – widoki i serializery
wywołują te funkcje po każdej zmianie figurek lub `done_figures`.
"""

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from .models import Project, ProjectFigure, Step


def default_figure_name(number: int) -> str:
    return f"Figurka {number}"


def _figures(project):
    """Świeże zapytanie (omija prefetch z widoku, który po zmianie byłby nieaktualny)."""
    return ProjectFigure.objects.filter(project=project)


def _project_steps(project):
    """Kroki projektu (z prefetchu, jeśli jest)."""
    return [step for stage in project.stages.all() for step in stage.steps.all()]


def recompute_step_done(step: Step, total_figures: int | None = None) -> bool:
    """Wylicza `is_done`/`done_at` kroku z `done_figures`. Zwraca True, gdy coś zapisano."""
    if total_figures is None:
        total_figures = ProjectFigure.objects.filter(project_id=step.stage.project_id).count()
    done_count = step.done_figures.count()
    is_done = total_figures > 0 and done_count >= total_figures
    if is_done == step.is_done and (is_done or step.done_at is None):
        return False
    step.is_done = is_done
    if is_done:
        step.done_at = step.done_at or timezone.now()
    else:
        step.done_at = None
    step.save(update_fields=["is_done", "done_at", "updated_at"])
    return True


def recompute_project_steps(project: Project) -> None:
    """Przelicza `is_done` wszystkich kroków projektu (po dodaniu/usunięciu figurki)."""
    total = _figures(project).count()
    for step in Step.objects.filter(stage__project=project).select_related("stage"):
        recompute_step_done(step, total)


def sync_quantity(project: Project) -> None:
    count = _figures(project).count()
    if project.quantity != count:
        project.quantity = count
        project.save(update_fields=["quantity", "updated_at"])


def refresh_project(project: Project) -> None:
    """Po zmianie liczby figurek: liczba sztuk + stan kroków."""
    sync_quantity(project)
    recompute_project_steps(project)


def add_figures(project: Project, names: list[str]) -> list[ProjectFigure]:
    start = (_figures(project).aggregate(m=Max("order"))["m"] or 0) + 1
    figures = ProjectFigure.objects.bulk_create(
        ProjectFigure(project=project, name=name, order=start + i) for i, name in enumerate(names)
    )
    refresh_project(project)
    return figures


def remove_figures(project: Project, figures) -> None:
    ProjectFigure.objects.filter(pk__in=[f.pk for f in figures]).delete()
    refresh_project(project)


@transaction.atomic
def set_figure_count(project: Project, quantity: int) -> None:
    """Dokłada figurki „Figurka N” albo usuwa ostatnie (wg kolejności), aż będzie `quantity` sztuk."""
    figures = list(_figures(project))
    current = len(figures)
    if quantity > current:
        add_figures(project, [default_figure_name(n) for n in range(current + 1, quantity + 1)])
    elif quantity < current:
        remove_figures(project, figures[quantity:])


@transaction.atomic
def set_step_done_figures(step: Step, figures) -> None:
    step.done_figures.set(figures)
    recompute_step_done(step)


@transaction.atomic
def set_step_done_all(step: Step, done: bool) -> None:
    """Zgodność wsteczna: `is_done` na kroku odhacza wszystkie figurki albo czyści odhaczenia."""
    step.done_figures.set(ProjectFigure.objects.filter(project_id=step.stage.project_id) if done else [])
    recompute_step_done(step)


def painted_map(project: Project) -> dict[int, bool]:
    """{id figurki: czy pomalowana} – nadpisanie albo wszystkie kroki odhaczone (projekt ma ≥1 krok)."""
    done_sets = [{f.pk for f in step.done_figures.all()} for step in _project_steps(project)]
    result = {}
    for figure in project.figures.all():
        if figure.is_painted_override is not None:
            result[figure.pk] = figure.is_painted_override
        else:
            result[figure.pk] = bool(done_sets) and all(figure.pk in done for done in done_sets)
    return result


def figures_progress(project: Project) -> dict[str, int]:
    painted = painted_map(project)
    return {"painted": sum(painted.values()), "total": len(painted)}
