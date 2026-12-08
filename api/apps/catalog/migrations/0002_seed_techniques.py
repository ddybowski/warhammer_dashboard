from django.db import migrations

TECHNIQUES = [
    ("Podkład (primer)", "Pierwsza warstwa na surowy model, która zapewnia przyczepność kolejnych farb."),
    ("Baza", "Równomierne pokrycie danej części modelu kolorem bazowym."),
    ("Warstwa (layer)", "Nakładanie jaśniejszych warstw farby na bazę z pozostawieniem cieni w zagłębieniach."),
    ("Wash / shade", "Rozcieńczona, ciemna farba spływająca w zagłębienia, która buduje cienie i głębię."),
    ("Drybrush", "Muskanie niemal suchym pędzlem po wypukłościach, aby podkreślić fakturę."),
    ("Highlight", "Rozjaśnienie najwyższych punktów i krawędzi, które symuluje padające światło."),
    ("Edge highlight", "Cienka, jasna linia na ostrych krawędziach elementów modelu."),
    ("Glaze", "Bardzo rozcieńczona, półprzezroczysta warstwa koloru do płynnej zmiany barwy lub tonu."),
    ("Blending", "Płynne łączenie dwóch kolorów lub odcieni, aby uzyskać gładki gradient."),
    ("Wet blending", "Mieszanie kolorów na modelu, gdy farba jest jeszcze mokra."),
    ("Kontrast", "Jednowarstwowe farby kontrastowe, które łączą bazę i cień w jednym kroku."),
    ("Airbrush", "Nakładanie farby aerografem w celu uzyskania gładkich przejść i dużych gradientów."),
    ("Stippling", "Nakładanie farby drobnymi punktami końcówką pędzla, np. do tekstur skóry czy kamienia."),
    ("Sponge (gąbka)", "Przykładanie kawałka gąbki z farbą, aby uzyskać efekt zniszczeń, odprysków lub tekstury."),
    ("Lakier", "Końcowe zabezpieczenie modelu lakierem matowym, satynowym lub błyszczącym."),
]


def seed(apps, schema_editor):
    Technique = apps.get_model("catalog", "Technique")
    for order, (name, description) in enumerate(TECHNIQUES, start=1):
        Technique.objects.get_or_create(name=name, defaults={"description": description, "order": order})


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
