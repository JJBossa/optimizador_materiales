from decimal import Decimal

from django.db import migrations


# Valores históricos de esta migración, independientes de cambios futuros al catálogo.
ESPESORES_INICIALES = (
    ('OSB', 122, 244, Decimal('11.1')),
    ('MDF', 122, 244, Decimal('18')),
    ('MDF', 183, 244, Decimal('18')),
    ('Melamina', 183, 244, Decimal('18')),
    ('Contrachapado', 122, 244, Decimal('15')),
    ('Tablero', 152, 244, Decimal('18')),
)


def completar_espesores(apps, schema_editor):
    Material = apps.get_model('cutless', 'Material')
    materiales = Material.objects.using(schema_editor.connection.alias).filter(
        es_predefinido=True, espesor_mm__isnull=True,
    )
    for nombre, ancho, alto, espesor in ESPESORES_INICIALES:
        materiales.filter(nombre=nombre, ancho=ancho, alto=alto).update(espesor_mm=espesor)


class Migration(migrations.Migration):
    dependencies = [('cutless', '0012_espesor_materiales')]

    operations = [
        migrations.RunPython(completar_espesores, reverse_code=migrations.RunPython.noop),
    ]
