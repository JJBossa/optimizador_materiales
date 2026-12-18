from decimal import Decimal
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from cutless.models import Material


ESPESORES_ESPERADOS = {
    ('OSB', 122, 244): Decimal('11.1'),
    ('MDF', 122, 244): Decimal('18'),
    ('MDF', 183, 244): Decimal('18'),
    ('Melamina', 183, 244): Decimal('18'),
    ('Contrachapado', 122, 244): Decimal('15'),
    ('Tablero', 152, 244): Decimal('18'),
}


class CrearMaterialesPredefinidosTests(TestCase):
    def ejecutar_comando(self):
        call_command('crear_materiales_predefinidos', stdout=StringIO())

    def test_crea_los_seis_espesores_y_conserva_la_edicion(self):
        self.ejecutar_comando()
        materiales = Material.objects.filter(es_predefinido=True)
        self.assertEqual(materiales.count(), 6)
        self.assertEqual(
            {(nombre, ancho, alto): espesor
             for nombre, ancho, alto, espesor in materiales.values_list('nombre', 'ancho', 'alto', 'espesor_mm')},
            ESPESORES_ESPERADOS,
        )
        self.assertFalse(materiales.exclude(precio=None).exists())

        osb = materiales.get(nombre='OSB')
        self.client.force_login(User.objects.create_superuser('admin-espesor-predefinido'))
        respuesta = self.client.post(reverse('cutless:editar_material', args=[osb.pk]), {
            'nombre': 'OSB', 'ancho': '122', 'alto': '244', 'unidad_medida': 'cm',
            'espesor_mm': '12,5', 'descripcion': osb.descripcion,
        })
        self.assertEqual(respuesta.status_code, 302)

        antes = list(materiales.order_by('pk').values())
        self.ejecutar_comando()
        self.assertEqual(list(materiales.order_by('pk').values()), antes)
        osb.refresh_from_db()
        self.assertEqual(osb.espesor_mm, Decimal('12.5'))

    def test_completa_nulos_sin_duplicar_ni_alterar_otras_fichas(self):
        osb = {'nombre': 'OSB', 'ancho': 122, 'alto': 244, 'precio': Decimal('15000.25')}
        objetivo = Material.objects.create(**osb, es_predefinido=True, descripcion='Ficha previa', unidad_medida='mm')
        configurado = Material.objects.create(**osb, es_predefinido=True, espesor_mm=Decimal('9.5'))
        personalizado = Material.objects.create(**osb, usuario=User.objects.create_user('tablero-propio'))
        anterior = {fila['id']: fila for fila in Material.objects.values()}

        self.ejecutar_comando()
        self.ejecutar_comando()

        self.assertEqual(Material.objects.count(), 8)
        anterior[objetivo.pk]['espesor_mm'] = Decimal('11.1')
        actuales = {fila['id']: fila for fila in Material.objects.filter(
            pk__in=[objetivo.pk, configurado.pk, personalizado.pk],
        ).values()}
        self.assertEqual(actuales, anterior)


class MigracionEspesoresPredefinidosTests(TransactionTestCase):
    def test_catalogo_vacio_requiere_el_comando_despues_de_migrar(self):
        origen = [('cutless', '0012_espesor_materiales')]
        destino = [('cutless', '0013_espesores_materiales_predefinidos')]
        ejecutor = MigrationExecutor(connection)
        ejecutor.migrate(origen)
        try:
            self.assertFalse(Material.objects.filter(es_predefinido=True).exists())
            ejecutor = MigrationExecutor(connection)
            ejecutor.migrate(destino)
            self.assertIn(destino[0], ejecutor.recorder.applied_migrations())
            self.assertFalse(Material.objects.filter(es_predefinido=True).exists())
        finally:
            ejecutor = MigrationExecutor(connection)
            ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())

        for _ in range(2):
            call_command('crear_materiales_predefinidos', stdout=StringIO())
            fichas = Material.objects.filter(es_predefinido=True).values_list('nombre', 'ancho', 'alto', 'espesor_mm')
            self.assertEqual(fichas.count(), len(ESPESORES_ESPERADOS))
            self.assertEqual({(nombre, ancho, alto): espesor for nombre, ancho, alto, espesor in fichas},
                             ESPESORES_ESPERADOS)

    def test_completa_solo_espesores_nulos_en_el_catalogo_estandar(self):
        origen = [('cutless', '0012_espesor_materiales')]
        ejecutor = MigrationExecutor(connection)
        ejecutor.migrate(origen)
        try:
            apps = ejecutor.loader.project_state(origen).apps
            MaterialAnterior = apps.get_model('cutless', 'Material')
            Optimizacion = apps.get_model('cutless', 'Optimizacion')
            Plantilla = apps.get_model('cutless', 'Plantilla')
            Presupuesto = apps.get_model('cutless', 'Presupuesto')
            usuario = apps.get_model('auth', 'User').objects.create(username='espesor-predefinido-historico')

            objetivos = {}
            for (nombre, ancho, alto), espesor in ESPESORES_ESPERADOS.items():
                material = MaterialAnterior.objects.create(
                    nombre=nombre, ancho=ancho, alto=alto, unidad_medida='mm',
                    es_predefinido=True, precio=Decimal('15000.75'), descripcion='Ficha histórica',
                )
                objetivos[material.pk] = espesor

            osb = {'nombre': 'OSB', 'ancho': 122, 'alto': 244}
            MaterialAnterior.objects.create(**osb, es_predefinido=True, espesor_mm=Decimal('12.5'))
            MaterialAnterior.objects.create(**osb, usuario=usuario)
            MaterialAnterior.objects.create(nombre='OSB', ancho=244, alto=122, es_predefinido=True)
            MaterialAnterior.objects.create(nombre='OSB especial', ancho=122, alto=244, es_predefinido=True)

            geometria = {'vistas_web': {'1': {'ancho': 122, 'alto': 244}}, 'num_piezas_colocadas': 1}
            tablero = {'ancho_tablero': 122, 'alto_tablero': 244, 'piezas': 'Pieza,40,50,1'}
            plan = Optimizacion.objects.create(
                usuario=usuario, material_id=next(iter(objetivos)), correlativo=1,
                resultado_generado=True, aprovechamiento_total=6.72, num_tableros=1,
                resultado_extra=geometria, precio_tablero=Decimal('25000.75'), mano_obra=Decimal('5000.25'),
                **tablero,
            )
            Plantilla.objects.create(usuario=usuario, nombre='Histórica', **tablero)
            presupuesto = Presupuesto.objects.create(
                usuario=usuario, numero='PRE-0001', precio_tablero=25000, costo_total=25000,
                fecha_validez=timezone.localdate(), estado='emitido', pdf='presupuestos/historico.pdf',
                detalle_emitido={'cliente': None, 'optimizaciones': [{'pk': plan.pk, 'codigo': 'OPT-0001'}]},
            )
            presupuesto.optimizaciones.add(plan)
            antes = list(MaterialAnterior.objects.order_by('pk').values())
            modelos_historicos = ('Optimizacion', 'Plantilla', 'Presupuesto')
            historicos = {nombre: list(apps.get_model('cutless', nombre).objects.order_by('pk').values())
                          for nombre in modelos_historicos}
        finally:
            ejecutor = MigrationExecutor(connection)
            ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())

        for fila in antes:
            fila['espesor_mm'] = objetivos.get(fila['id'], fila['espesor_mm'])
        self.assertEqual(list(Material.objects.order_by('pk').values()), antes)
        actuales = ejecutor.loader.project_state().apps
        for nombre, filas in historicos.items():
            self.assertEqual(list(actuales.get_model('cutless', nombre).objects.order_by('pk').values()), filas)
        relacion = actuales.get_model('cutless', 'Presupuesto').objects.get(pk=presupuesto.pk).optimizaciones
        self.assertEqual(list(relacion.values_list('pk', flat=True)), [plan.pk])
