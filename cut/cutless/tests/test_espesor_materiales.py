from decimal import Decimal
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook
from PIL import Image
from reportlab import rl_config

from cutless.models import Material, Optimizacion, Plantilla, Presupuesto, TableroOptimizacion


class EspesorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user('espesor')
        cls.otro = User.objects.create_user('otro-espesor')
        cls.material = Material.objects.create(
            usuario=cls.usuario, nombre='OSB', ancho=122, alto=244, espesor_mm=Decimal('11.1'),
        )

    def setUp(self):
        self.client.force_login(self.usuario)

    def post_plan(self, ruta='index', plan=None, **campos):
        datos = {
            'ancho': '122', 'alto': '244', 'unidad_medida': 'cm', 'margen_corte': '3',
            'form-TOTAL_FORMS': '1', 'form-INITIAL_FORMS': '0',
            'form-0-nombre': 'Pieza', 'form-0-ancho': '40', 'form-0-alto': '50', 'form-0-cantidad': '1',
        }
        datos.update(campos)
        return self.client.post(reverse('cutless:' + ruta, args=[plan.pk] if plan else []), datos)

    def test_catalogo_alta_edicion_validacion_y_consulta(self):
        alta = reverse('cutless:crear_material')
        datos = {'nombre': 'Tablero personal', 'ancho': '1220', 'alto': '2440', 'unidad_medida': 'mm'}
        self.assertEqual(self.client.post(alta, datos).status_code, 302)
        material = Material.objects.get(nombre=datos['nombre'])
        self.assertIsNone(material.espesor_mm)
        edicion = reverse('cutless:editar_material', args=[material.pk])
        for valor in ('0', '-1', 'NaN', 'inf', 'material', '1e3', '1,1234', '10000', '1.2,3'):
            with self.subTest(valor=valor):
                self.assertTrue(self.client.post(edicion, {**datos, 'espesor_mm': valor}).context['form']
                                .has_error('espesor_mm'))
        for valor, esperado in (('11,1', Decimal('11.1')), ('12.345', Decimal('12.345')), ('', None)):
            with self.subTest(valor=valor):
                self.assertEqual(self.client.post(edicion, {**datos, 'espesor_mm': valor}).status_code, 302)
                material.refresh_from_db()
                self.assertEqual((material.ancho, material.alto, material.espesor_mm), (122, 244, esperado))
        response = self.client.get(reverse('cutless:lista_materiales'))
        self.assertContains(response, '11,1 mm')
        self.assertContains(response, 'No especificado')

    def test_catalogo_admin_admite_espesor_decimal(self):
        admin = User.objects.create_superuser('admin-espesor')
        self.client.force_login(admin)
        alta = reverse('admin:cutless_material_add')
        datos = {'nombre': 'Tablero compartido', 'ancho': '122', 'alto': '244', 'unidad_medida': 'cm',
                 'es_predefinido': 'on', 'espesor_mm': '6,35'}
        self.assertEqual(self.client.post(alta, datos).status_code, 302)
        material = Material.objects.get(nombre=datos['nombre'])
        self.assertEqual(material.espesor_mm, Decimal('6.35'))
        self.assertContains(self.client.get(reverse('admin:cutless_material_changelist')), '6,35 mm')
        alta_plan = self.client.get(reverse('admin:cutless_optimizacion_add'))
        self.assertContains(alta_plan, 'data-espesor-mm="6,35"')
        self.assertContains(alta_plan, 'cutless/js/espesor-material.js')

    def test_espesor_manual_y_edicion_exclusiva_conservan_plan_guardado(self):
        self.assertEqual(self.post_plan(ancho='1,22', alto='2,44', unidad_medida='m',
                                        **{'form-0-ancho': '0,4', 'form-0-alto': '0,5'},
                                        medida_habitual='osb-122x244', espesor_mm='6,35').status_code, 302)
        plan = Optimizacion.objects.get(usuario=self.usuario)
        self.assertEqual((plan.ancho_tablero, plan.alto_tablero, plan.espesor_mm), (122, 244, Decimal('6.35')))
        resultado = plan.resultado_extra
        tableros = list(plan.tableros.values())
        fecha_generacion = plan.resultado_generado_en
        with patch('cutless.views.optimization.generar_grafico', side_effect=AssertionError('No recalcular')):
            self.assertEqual(self.post_plan('editar_optimizacion', plan, ancho='1,22', alto='2,44',
                                            unidad_medida='m', **{'form-0-ancho': '0,4', 'form-0-alto': '0,5'},
                                            medida_habitual='osb-122x244', espesor_mm='18').status_code, 302)
        plan.refresh_from_db()
        self.assertEqual(plan.espesor_mm, Decimal('18'))
        self.assertEqual((plan.resultado_extra, list(plan.tableros.values()), plan.resultado_generado_en),
                         (resultado, tableros, fecha_generacion))

    def test_catalogo_cambiado_no_modifica_edicion_ni_copia_incluso_con_nulo(self):
        self.assertEqual(self.post_plan(material=self.material.pk).status_code, 302)
        self.assertEqual(self.post_plan(material=self.material.pk, espesor_mm='').status_code, 302)
        Material.objects.filter(pk=self.material.pk).update(espesor_mm=Decimal('18'))
        for plan, esperado in zip(Optimizacion.objects.order_by('pk'), (Decimal('11.1'), None), strict=True):
            self.assertEqual(plan.espesor_mm, esperado)
            edicion = reverse('cutless:editar_optimizacion', args=[plan.pk])
            copia = reverse('cutless:duplicar_optimizacion', args=[plan.pk])
            self.assertEqual(self.client.get(edicion).context['tablero_form'].fields['espesor_mm'].initial, esperado)
            formulario = self.client.get(copia).context['tablero_form']
            self.assertEqual(formulario.fields['espesor_mm'].initial, esperado)
            self.assertEqual(self.post_plan('editar_optimizacion', plan, material=self.material.pk).status_code, 302)
            self.assertEqual(self.post_plan(material=self.material.pk,
                                            origen_medidas=formulario['origen_medidas'].value()).status_code, 302)
            plan.refresh_from_db()
            self.assertEqual(plan.espesor_mm, esperado)
            self.assertEqual(Optimizacion.objects.latest('pk').espesor_mm, esperado)

    def test_plantilla_precargada_preserva_espesor_al_usarla(self):
        self.assertEqual(self.post_plan(espesor_mm='11,1').status_code, 302)
        plan = Optimizacion.objects.get()
        ruta = reverse('cutless:crear_plantilla') + f'?optimizacion={plan.pk}'
        self.assertEqual(self.client.get(ruta).context['form']['espesor_mm'].value(), '11,1')
        datos = {'nombre': 'Plantilla de prueba', 'categoria': 'otros', 'ancho_tablero': '122',
                 'alto_tablero': '244', 'unidad_medida': 'cm', 'piezas': 'Pieza,40,50,1'}
        self.assertEqual(self.client.post(ruta, datos).status_code, 302)
        plantilla = Plantilla.objects.get()
        self.assertEqual(plantilla.espesor_mm, Decimal('11.1'))
        usada = self.client.get(reverse('cutless:usar_plantilla', args=[plantilla.pk]))
        self.assertEqual(usada.context['tablero_form']['espesor_mm'].value(), '11,1')
        self.assertEqual(self.post_plan(origen_medidas=usada.context['tablero_form']['origen_medidas'].value())
                         .status_code, 302)
        self.assertEqual(Optimizacion.objects.latest('pk').espesor_mm, Decimal('11.1'))

    def test_consulta_y_exportaciones_muestran_espesor_historico_sin_recalcular(self):
        casos = (
            ('11,1', '11,1 mm', 11.1, 'm', '1,22', '2,44', '0,4', '0,5'),
            ('18', '18 mm', 18, 'mm', '1220', '2440', '400', '500'),
            ('', 'No especificado', 'No especificado', 'cm', '122', '244', '40', '50'),
        )
        for entrada, esperado, excel, unidad, ancho, alto, ancho_pieza, alto_pieza in casos:
            with self.subTest(espesor=entrada, unidad=unidad):
                self.assertEqual(self.post_plan(
                    material=self.material.pk, ancho=ancho, alto=alto, unidad_medida=unidad, espesor_mm=entrada,
                    **{'form-0-ancho': ancho_pieza, 'form-0-alto': alto_pieza},
                ).status_code, 302)
                plan = Optimizacion.objects.latest('pk')
                Material.objects.filter(pk=self.material.pk).update(espesor_mm=Decimal('25'))
                antes = Optimizacion.objects.filter(pk=plan.pk).values().get()
                tableros = list(plan.tableros.values())
                with patch('cutless.services.optimization._regenerar_grafico', side_effect=AssertionError('No recalcular')):
                    for ruta in ('resultado', 'imprimir_plan_corte'):
                        respuesta = self.client.get(reverse('cutless:' + ruta, args=[plan.pk]))
                        self.assertContains(respuesta, esperado)
                        self.assertContains(respuesta, 'Espesor (mm)')
                        self.assertContains(respuesta, f'{ancho} × {alto} {unidad}')
                    self.assertContains(self.client.get(reverse('cutless:historial')), esperado)

                    visor_url = reverse('cutless:api_tableros', args=[plan.pk])
                    visor = self.client.get(visor_url, {'modo': 'visor', 'presentacion': 'horizontal', 'tablero': 1})
                    self.assertIn(f'<strong>{esperado}</strong>', visor.json()['panel'])

                    respuesta = self.client.get(reverse('cutless:descargar_excel', args=[plan.pk]))
                    with BytesIO(respuesta.content) as archivo:
                        libro = load_workbook(archivo)
                        self.assertEqual(dict(libro['Resumen'].values)['Espesor (mm):'], excel)
                        self.assertEqual(libro['Piezas']['B1'].value, f'Ancho ({unidad})')
                        self.assertEqual(libro['Piezas']['G1'].value, 'Espesor (mm)')
                        self.assertEqual(libro['Piezas']['G2'].value, excel)
                        libro.close()

                    with patch.object(rl_config, 'pageCompression', 0):
                        respuesta = self.client.get(reverse('cutless:descargar_pdf', args=[plan.pk]))
                        pdf = b''.join(respuesta.streaming_content)
                    self.assertGreaterEqual(pdf.count(f'Espesor de tablero: {esperado}'.encode('ascii')), 3)
                    self.assertGreaterEqual(pdf.count(rb'Espesor \(mm\)'), 2)

                    respuesta = self.client.get(reverse('cutless:descargar_png', args=[plan.pk]))
                    with Image.open(BytesIO(b''.join(respuesta.streaming_content))) as png:
                        self.assertEqual(png.info['Description'], f'Espesor de tablero: {esperado}')
                self.assertEqual(Optimizacion.objects.filter(pk=plan.pk).values().get(), antes)
                self.assertEqual(list(plan.tableros.values()), tableros)

    def test_presupuesto_emitido_congela_espesor_y_mantiene_total(self):
        self.assertEqual(self.post_plan(espesor_mm='11,1').status_code, 302)
        plan = Optimizacion.objects.get()
        alta = reverse('cutless:crear_presupuesto')
        self.assertEqual(self.client.post(alta, {
            'optimizaciones': [plan.pk], 'precio_tablero': '25000', 'mano_obra': '5000',
            'fecha_validez': timezone.localdate().isoformat(), 'accion': 'emitir',
        }).status_code, 302)
        presupuesto = Presupuesto.objects.get()
        self.assertEqual(Decimal(presupuesto.detalle_emitido['optimizaciones'][0]['espesor_mm']), Decimal('11.1'))
        Optimizacion.objects.filter(pk=plan.pk).update(espesor_mm=Decimal('18'))
        self.assertEqual(presupuesto.total_vigente, Decimal('30000'))
        detalle = reverse('cutless:detalle_presupuesto', args=[presupuesto.pk])
        self.assertContains(self.client.get(detalle), '11,1 mm')
        del presupuesto.detalle_emitido['optimizaciones'][0]['espesor_mm']
        presupuesto.save(update_fields=['detalle_emitido'])
        self.assertContains(self.client.get(detalle), 'No especificado')

    def test_permiso_de_costos_y_aislamiento_no_bloquean_espesor_manual(self):
        self.assertEqual(self.post_plan(espesor_mm='0').context['tablero_form'].errors.keys(), {'espesor_mm'})
        self.assertEqual(self.post_plan(material=self.material.pk, espesor_mm='11,1').status_code, 302)
        plan = Optimizacion.objects.get()
        self.client.logout()
        self.assertEqual(self.client.get(reverse('cutless:resultado', args=[plan.pk])).status_code, 302)
        self.client.force_login(self.otro)
        self.assertEqual(self.client.get(reverse('cutless:duplicar_optimizacion', args=[plan.pk])).status_code, 404)
        self.assertTrue(self.post_plan(material=self.material.pk).context['tablero_form'].has_error('material'))
        self.otro.perfil.puede_ver_historial_costos = False
        self.otro.perfil.save(update_fields=['puede_ver_historial_costos'])
        self.assertEqual(self.client.get(reverse('cutless:index')).context['materiales_data'], {})
        self.assertEqual(self.post_plan(material=self.material.pk, espesor_mm='9').status_code, 302)
        nuevo = Optimizacion.objects.get(usuario=self.otro)
        self.assertEqual((nuevo.material_id, nuevo.espesor_mm), (None, Decimal('9')))

    def test_base_rechaza_espesor_no_positivo(self):
        for valor in (0, -1):
            with self.subTest(valor=valor), self.assertRaises(IntegrityError), transaction.atomic():
                Material.objects.filter(pk=self.material.pk).update(espesor_mm=valor)


class MigracionEspesorTests(TransactionTestCase):
    def test_migrar_conserva_optimizacion_tablero_y_documento_historicos(self):
        origen = [('cutless', '0011_presupuesto_estado_emitido')]
        ejecutor = MigrationExecutor(connection)
        ejecutor.migrate(origen)
        try:
            apps = ejecutor.loader.project_state(origen).apps
            usuario = apps.get_model('auth', 'User').objects.create(username='espesor-historico')
            material = apps.get_model('cutless', 'Material').objects.create(
                usuario=usuario, nombre='OSB histórico', ancho=122, alto=244,
            )
            datos = {'ancho_tablero': 122, 'alto_tablero': 244, 'piezas': 'Pieza,40,50,1'}
            plan = apps.get_model('cutless', 'Optimizacion').objects.create(
                usuario=usuario, material=material, correlativo=1, resultado_generado=True,
                aprovechamiento_total=6.72, num_tableros=1, resultado_extra={'vistas_web': {'1': {'ancho': 122}}},
                **datos,
            )
            plantilla = apps.get_model('cutless', 'Plantilla').objects.create(usuario=usuario, nombre='Histórica',
                                                                             **datos)
            tablero = apps.get_model('cutless', 'TableroOptimizacion').objects.create(
                optimizacion_id=plan.pk, numero=1, area_usada=2000, desperdicio=27768, porcentaje_uso=6.72,
                imagen='optimizaciones/tableros/historico.png',
            )
            emitido = apps.get_model('cutless', 'Presupuesto').objects.create(
                usuario=usuario, numero='PRE-0001', precio_tablero=25000, costo_total=25000,
                fecha_validez=timezone.localdate(), estado='emitido', pdf='presupuestos/historico.pdf',
                detalle_emitido={'cliente': None, 'optimizaciones': [{'pk': plan.pk, 'codigo': 'OPT-0001'}]},
            )
            emitido.optimizaciones.add(plan)
        finally:
            ejecutor = MigrationExecutor(connection)
            ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())

        self.assertIsNone(Material.objects.get(pk=material.pk).espesor_mm)
        self.assertIsNone(Plantilla.objects.get(pk=plantilla.pk).espesor_mm)
        nuevo = Optimizacion.objects.get(pk=plan.pk)
        self.assertIsNone(nuevo.espesor_mm)
        self.assertEqual((nuevo.resultado_extra, nuevo.aprovechamiento_total, nuevo.material_id),
                         (plan.resultado_extra, plan.aprovechamiento_total, material.pk))
        self.assertEqual(TableroOptimizacion.objects.get(pk=tablero.pk).imagen.name, tablero.imagen.name)
        actual = Presupuesto.objects.get(pk=emitido.pk)
        self.assertEqual((actual.detalle_emitido, actual.pdf.name, actual.optimizaciones.get().pk),
                         (emitido.detalle_emitido, emitido.pdf.name, plan.pk))
