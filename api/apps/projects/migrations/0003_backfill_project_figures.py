from django.db import migrations


def create_figures(apps, schema_editor):
    """Każdy istniejący projekt dostaje `quantity` figurek „Figurka 1…N”; kroki zrobione – odhaczone na wszystkich."""
    Project = apps.get_model("projects", "Project")
    ProjectFigure = apps.get_model("projects", "ProjectFigure")
    Step = apps.get_model("projects", "Step")
    through = Step.done_figures.through

    for project in Project.objects.all().iterator():
        if ProjectFigure.objects.filter(project=project).exists():
            continue
        count = max(project.quantity, 1)
        figures = ProjectFigure.objects.bulk_create(
            ProjectFigure(project=project, name=f"Figurka {n}", order=n) for n in range(1, count + 1)
        )
        if count != project.quantity:
            Project.objects.filter(pk=project.pk).update(quantity=count)
        done_steps = Step.objects.filter(stage__project=project, is_done=True).values_list("pk", flat=True)
        through.objects.bulk_create(
            through(step_id=step_id, projectfigure_id=figure.pk) for step_id in done_steps for figure in figures
        )


def delete_figures(apps, schema_editor):
    """Cofnięcie: usuwa figurki (i odhaczenia); `quantity` i `is_done` zostają bez zmian."""
    apps.get_model("projects", "ProjectFigure").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0002_figures_and_step_titles"),
    ]

    operations = [
        migrations.RunPython(create_figures, delete_figures),
    ]
