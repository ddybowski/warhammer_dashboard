from django.db import migrations

KINDS = ["Rycerz", "Ork", "Nieumarły", "Potwór", "Inne"]


def seed(apps, schema_editor):
    MiniatureKind = apps.get_model("catalog", "MiniatureKind")
    for order, name in enumerate(KINDS, start=1):
        MiniatureKind.objects.get_or_create(name=name, defaults={"order": order})


def unseed(apps, schema_editor):
    apps.get_model("catalog", "MiniatureKind").objects.filter(name__in=KINDS).delete()


class Migration(migrations.Migration):
    dependencies = [("catalog", "0003_polka_catalog")]

    operations = [migrations.RunPython(seed, unseed)]
