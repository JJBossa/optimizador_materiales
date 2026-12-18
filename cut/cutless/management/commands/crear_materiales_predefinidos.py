"""Inicializa el catálogo de tableros estándar del sistema."""

from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import connection, transaction

from cutless.models import Material


MATERIALES_PREDEFINIDOS = (
    ('OSB', 122, 244, 'Tablero OSB estándar 122×244 cm', Decimal('11.1')),
    ('MDF', 122, 244, 'Tablero MDF estándar 122×244 cm', Decimal('18')),
    ('MDF', 183, 244, 'Tablero MDF estándar 183×244 cm', Decimal('18')),
    ('Melamina', 183, 244, 'Tablero de Melamina estándar 183×244 cm', Decimal('18')),
    ('Contrachapado', 122, 244, 'Tablero de Contrachapado estándar 122×244 cm', Decimal('15')),
    ('Tablero', 152, 244, 'Tablero estándar 152×244 cm', Decimal('18')),
)


class Command(BaseCommand):
    help = 'Crea los materiales predefinidos faltantes y completa sus espesores'

    @transaction.atomic
    def handle(self, *args, **options):
        if connection.vendor == 'postgresql':
            # Serializa las altas concurrentes aunque el catálogo todavía esté vacío.
            tabla = connection.ops.quote_name(Material._meta.db_table)
            with connection.cursor() as cursor:
                cursor.execute(f'LOCK TABLE {tabla} IN SHARE ROW EXCLUSIVE MODE')

        creados = 0
        actualizados = 0
        for nombre, ancho, alto, descripcion, espesor in MATERIALES_PREDEFINIDOS:
            clave = {'es_predefinido': True, 'nombre': nombre, 'ancho': ancho, 'alto': alto}
            materiales = Material.objects.filter(**clave)
            etiqueta = f'{nombre} ({ancho}x{alto} cm)'
            if not materiales.exists():
                Material.objects.create(
                    **clave, unidad_medida='cm', descripcion=descripcion, espesor_mm=espesor,
                )
                creados += 1
                self.stdout.write(self.style.SUCCESS(f'[OK] Creado: {etiqueta}'))
                continue

            completados = materiales.filter(espesor_mm__isnull=True).update(espesor_mm=espesor)
            actualizados += completados
            if completados:
                self.stdout.write(self.style.SUCCESS(f'[ACTUALIZADO] Espesor: {etiqueta}'))
            else:
                self.stdout.write(self.style.NOTICE(f'[YA EXISTE] {etiqueta}'))

        self.stdout.write(self.style.SUCCESS(
            f'\nProceso completado: {creados} creados, {actualizados} actualizados',
        ))
