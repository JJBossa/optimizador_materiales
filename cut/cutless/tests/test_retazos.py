import re
from copy import deepcopy
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from openpyxl import load_workbook
from PIL import Image
from reportlab import rl_config

from cutless.board_presets import CATALOGO
from cutless.exports.remnant_labels import generar_etiquetas_retazos
from cutless.models import Material, Optimizacion
from cutless.packing import reserva_sierra
from cutless.pieces import serializar_piezas
from cutless.render import generar_grafico
from cutless.services.board_presentation import preparar_plano_horizontal
from cutless.services.optimization import persistir_resultado_optimizacion
from cutless.services.remnants import SIN_GEOMETRIA, datos_retazos


class GeometriaRetazosTests(SimpleTestCase):
    def test_particion_de_sobrante_irregular_sin_solapamientos(self):
        vista = {'ancho': 100, 'alto': 125, 'piezas': [
            {'x': 0, 'y': 0, 'ancho': 50, 'alto': 60, 'numero': 1, 'nombre': 'A', 'color': '#f0a29a'},
            {'x': 50.3, 'y': 0, 'ancho': 49.68, 'alto': 32, 'numero': 2, 'nombre': 'B', 'color': '#bcd7a9'},
            {'x': 50.3, 'y': 32.3, 'ancho': 49.38, 'alto': 92.7, 'numero': 3, 'nombre': 'C', 'color': '#ceb3d9'},
        ]}
        vista['catalogo'] = vista['piezas']
        original = deepcopy(vista)
        margen = .3
        plano = preparar_plano_horizontal(vista, 'in', margen)
        retazos = plano['sobrantes']
        referencias = [r['referencia'] for r in retazos]
        self.assertEqual(referencias, [f'R{i:02d}' for i in range(1, len(retazos)+1)])
        self.assertGreater(len(retazos), 1)
        self.assertTrue(any(min(r['ancho'], r['alto']) < .1 for r in retazos))
        reservas = []
        for pieza in vista['piezas']:
            x, y, w, h = (pieza[k] for k in ('x', 'y', 'ancho', 'alto'))
            w, h = reserva_sierra(w, h, x, y, 100, 125, margen)
            reservas.append((125-y-h, x, h, w))
        for i, a in enumerate(retazos):
            x, y, w, h = (a[k] for k in ('x', 'y', 'ancho', 'alto'))
            self.assertAlmostEqual(a['superficie'], w*h/(2.54**2), places=6)
            self.assertGreater(w*h, 0)
            self.assertLessEqual(x+w, plano['ancho']+1e-9)
            self.assertLessEqual(y+h, plano['alto']+1e-9)
            otros = [(b['x'], b['y'], b['ancho'], b['alto']) for b in retazos[i+1:]]
            for bx, by, bw, bh in reservas + otros:
                self.assertTrue(min(x+w, bx+bw)-max(x, bx) < 1e-9
                                or min(y+h, by+bh)-max(y, by) < 1e-9)
        self.assertAlmostEqual(sum(w*h for _, _, w, h in reservas) +
                               plano['area_sobrante_cm2'], 125*100)
        self.assertEqual(vista, original)
        vista['piezas'].reverse()
        self.assertEqual(preparar_plano_horizontal(vista, 'in', margen)['sobrantes'], retazos)

    def test_diferencia_tablero_lleno_vacio_y_geometria_incompleta(self):
        pieza = dict(x=0, y=0, ancho=100, alto=99.7, numero=1, nombre='A', color='#123456')
        vista = dict(ancho=100, alto=100, piezas=[pieza], catalogo=[pieza])
        self.assertEqual(preparar_plano_horizontal(vista, 'mm', .3)['sobrantes'], [])
        self.assertIsNone(preparar_plano_horizontal({**vista, 'piezas': []}, 'mm', .3, cantidad=1))
        self.assertIsNone(preparar_plano_horizontal(vista, 'mm', None))
        self.assertIsNone(preparar_plano_horizontal({**vista, 'piezas': [{'x': 10}]}, 'mm', .3))
        plano = preparar_plano_horizontal(dict(ancho=100, alto=100, piezas=[], catalogo=[]), 'm', .3)
        retazo, = plano['sobrantes']
        self.assertEqual((retazo['referencia'], retazo['medida_ancho'], retazo['medida_alto'], retazo['superficie']),
                         ('R01', 1, 1, 1))


class RetazosVistasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user('propietario_retazos')
        cls.usuario.perfil.preferencias_menu = {'_inicio_completado': True}
        cls.usuario.perfil.save()
        cls.otro = User.objects.create_user('otro_retazos')
        cls.material = Material.objects.create(usuario=cls.usuario, nombre='=OSB histórico', ancho=122, alto=244)
        piezas = [(80, 65, 3), (85, 45, 2), (30, 140, 1), (60, 185, 1), (45, 45, 2)]
        nombres = list('ABCDE')
        cls.opt = Optimizacion(
            usuario=cls.usuario, ancho_tablero=122, alto_tablero=244, unidad_medida='m',
            piezas=serializar_piezas([dict(nombre=n, ancho=w/100, alto=h/100, cantidad=c)
                                      for n, (w, h, c) in zip(nombres, piezas)]),
            espesor_mm=Decimal('11.1'), material=cls.material, margen_corte=.3,
            precio_tablero=Decimal('25000'),
        )
        _, cls.aprovechamiento, cls.info = generar_grafico(
            piezas, 122, 244, 'cm', False, .3, nombres, incluir_png=False,
        )
        persistir_resultado_optimizacion(cls.opt, None, cls.info, cls.aprovechamiento,
                                         medida_habitual='osb-122x244')

    def setUp(self):
        self.client.force_login(self.usuario)
        self.etiquetas_url = self.url('imprimir_etiquetas')

    def url(self, vista, *args):
        return reverse('cutless:'+vista, args=args or [self.opt.pk])

    def etiquetas(self):
        respuesta = self.client.get(self.etiquetas_url)
        return [resto['identificador'] for tablero in respuesta.context['tableros']
                for resto in tablero['retazos']['lista']]

    def post_etiquetas(self, seleccion, revision=None):
        return self.client.post(self.etiquetas_url, {
            'revision': revision or datos_retazos(self.opt)['revision'],
            'retazos': seleccion,
        })

    def test_cada_medida_habitual_registra_material_con_y_sin_costos(self):
        for permiso in (True, False):
            self.usuario.perfil.puede_ver_historial_costos = permiso
            self.usuario.perfil.save(update_fields=['puede_ver_historial_costos'])
            for clave, nombre, ancho, alto in CATALOGO:
                with self.subTest(permiso=permiso, clave=clave):
                    respuesta = self.client.post(reverse('cutless:index'), {
                        'unidad_medida': 'mm', 'ancho': ancho*10, 'alto': alto*10,
                        'medida_habitual': clave, 'margen_corte': 3,
                        'form-TOTAL_FORMS': 1, 'form-INITIAL_FORMS': 0,
                        'form-0-nombre': 'Panel', 'form-0-ancho': 200,
                        'form-0-alto': 200, 'form-0-cantidad': 1,
                    })
                    opt = Optimizacion.objects.filter(usuario=self.usuario).latest('pk')
                    self.assertRedirects(respuesta, self.url('resultado', opt.pk), fetch_redirect_response=False)
                    self.assertIsNone(opt.material_id)
                    self.assertIsNone(opt.precio_tablero)
                    self.assertEqual(opt.resultado_extra['medida_habitual'], clave)
                    self.assertEqual(opt.resultado_extra['material_retazos'], nombre)
                    with patch('cutless.services.remnants.medida_valida', side_effect=AssertionError('Usar el nombre guardado')):
                        self.assertEqual(datos_retazos(opt)['material'], nombre)

    def test_medidas_historicas_exigen_una_clave_compatible(self):
        for clave, nombre, ancho, alto in CATALOGO:
            with self.subTest(clave=clave):
                opt = Optimizacion(ancho_tablero=ancho, alto_tablero=alto, espesor_mm=Decimal('18'),
                                   resultado_extra={'medida_habitual': clave})
                self.assertEqual(datos_retazos(opt)['material'], nombre)
                opt.ancho_tablero = ancho + 1
                self.assertEqual(datos_retazos(opt)['material'], 'No especificado')
                opt.ancho_tablero = ancho
                opt.resultado_extra['medida_habitual'] = 'clave-desconocida'
                self.assertEqual(datos_retazos(opt)['material'], 'No especificado')
                opt.resultado_extra = {}
                self.assertEqual(datos_retazos(opt)['material'], 'No especificado')

    def test_material_habitual_historico_aparece_en_consultas_y_descargas_sin_guardar(self):
        nombre = 'Contrachapado'
        self.opt.material = None
        self.opt.resultado_extra.pop('material_retazos')
        self.opt.resultado_extra['medida_habitual'] = 'contrachapado'
        self.opt.save(update_fields=['material', 'resultado_extra'])
        self.usuario.perfil.puede_ver_historial_costos = False
        self.usuario.perfil.save(update_fields=['puede_ver_historial_costos'])
        antes = Optimizacion.objects.values().get(pk=self.opt.pk)
        tableros = list(self.opt.tableros.values())

        with patch('cutless.services.optimization._regenerar_grafico', side_effect=AssertionError('No recalcular')):
            for ruta in ('resultado', 'imprimir_plan_corte', 'imprimir_etiquetas'):
                with self.subTest(ruta=ruta):
                    respuesta = self.client.get(self.url(ruta))
                    self.assertContains(respuesta, nombre)
                    self.assertEqual(respuesta.context['datos_retazos']['material'], nombre)
            self.assertContains(self.client.get(reverse('cutless:historial')), f'Material {nombre}')
            visor = self.client.get(self.url('api_tableros'), {'modo': 'visor'})
            self.assertIn(nombre, visor.json()['panel'])
            with patch.object(rl_config, 'pageCompression', 0):
                pdf = b''.join(self.client.get(self.url('descargar_pdf')).streaming_content)
                etiqueta = b''.join(self.post_etiquetas(self.etiquetas()[:1]).streaming_content)
            self.assertIn(b'(Contrachapado)', pdf)
            self.assertIn(b'Material: Contrachapado', etiqueta)
            xlsx = self.client.get(self.url('descargar_excel'))
            libro = load_workbook(BytesIO(xlsx.content))
            self.assertIn(nombre, [celda.value for celda in libro['Retazos']['D']])
            libro.close()
            png = b''.join(self.client.get(self.url('descargar_png')).streaming_content)
            with Image.open(BytesIO(png)) as imagen:
                self.assertIn(f' | {nombre} | ', imagen.info['Retazos'])

        self.assertEqual(Optimizacion.objects.values().get(pk=self.opt.pk), antes)
        self.assertEqual(list(self.opt.tableros.values()), tableros)

    def test_referencias_estables_en_resultado_historial_visor_y_exportaciones(self):
        antes = Optimizacion.objects.values().get(pk=self.opt.pk)
        self.material.nombre = 'Nombre actualizado'
        self.material.save(update_fields=['nombre'])
        with patch('cutless.services.optimization._regenerar_grafico', side_effect=AssertionError('No recalcular')):
            referencias = self.etiquetas()
            self.assertGreater(len(referencias), 2)
            self.assertEqual(len(referencias), len(set(referencias)))
            self.assertTrue(any(r.endswith('-T01-R01') for r in referencias))
            self.assertTrue(any(r.endswith('-T02-R01') for r in referencias))
            resultado = self.client.get(self.url('resultado'))
            self.assertContains(resultado, referencias[0])
            self.assertContains(resultado, '=OSB histórico')
            historial = self.client.get(reverse('cutless:historial'))
            self.assertContains(historial, 'Retazos del tablero 1')
            self.assertContains(historial, 'data-remnant-marker="R01"')
            visor = self.client.get(self.url('api_tableros'), {'modo': 'visor', 'tablero': 1})
            self.assertIn(referencias[0], visor.json()['panel'])
            self.assertNotIn('25000', visor.json()['panel'])
            excel = self.client.get(self.url('descargar_excel'))
            with BytesIO(excel.content) as archivo:
                hoja = load_workbook(archivo)['Retazos']
                self.assertEqual(hoja['B4'].value, len([r for r in referencias if '-T01-' in r]))
                celdas = [fila for fila in hoja.iter_rows() if fila[2].value in referencias]
                self.assertEqual([fila[2].value for fila in celdas], referencias)
                self.assertTrue(all(fila[3].data_type == 's' and fila[3].value == '=OSB histórico' for fila in celdas))
                self.assertTrue(all(fila[6].value == 11.1 for fila in celdas))
            with patch.object(rl_config, 'pageCompression', 0):
                pdf = b''.join(self.client.get(self.url('descargar_pdf')).streaming_content)
            self.assertIn(b'Retazos del tablero', pdf)
            self.assertIn(referencias[0].rsplit('-', 1)[0].encode(), pdf)
            png = b''.join(self.client.get(self.url('descargar_png')).streaming_content)
            with Image.open(BytesIO(png)) as imagen:
                self.assertIn(referencias[0], imagen.info['Retazos'])
                self.assertIn('m²', imagen.info['Retazos'])
        self.assertEqual(Optimizacion.objects.values().get(pk=self.opt.pk), antes)

    def test_etiquetas_individuales_multiples_y_todas_con_o_sin_permiso_de_costos(self):
        referencias = self.etiquetas()
        for permiso in (True, False):
            self.usuario.perfil.puede_ver_historial_costos = permiso
            self.usuario.perfil.save(update_fields=['puede_ver_historial_costos'])
            for seleccion in ([referencias[-1]], [referencias[0], referencias[-1]], referencias):
                with self.subTest(permiso=permiso, seleccion=len(seleccion)):
                    with patch.object(rl_config, 'pageCompression', 0):
                        respuesta = self.post_etiquetas(seleccion + seleccion[:1])
                        pdf = b''.join(respuesta.streaming_content)
                    self.assertEqual(respuesta['Content-Type'], 'application/pdf')
                    self.assertEqual(pdf.count(b'Retazo potencialmente reutilizable'), len(seleccion))
                    for referencia in referencias:
                        self.assertEqual(referencia.encode() in pdf, referencia in seleccion)
                    self.assertIn(b'11,1 mm', pdf)
                    self.assertNotIn(b'25000', pdf)

    def test_paginacion_a4_y_seleccion_compacta(self):
        respuesta = self.client.get(self.etiquetas_url)
        datos = respuesta.context['datos_retazos']
        resto = respuesta.context['tableros'][0]['retazos']['lista'][0]
        etiquetas = [
            (i, {**resto, 'identificador': f"{datos['codigo']}-V{datos['revision']}-T{i:02d}-R01"})
            for i in range(1, 14)
        ]
        with generar_etiquetas_retazos(etiquetas, datos) as archivo:
            pdf = archivo.read()
        self.assertEqual(len(re.findall(rb'/Type\s*/Page\b', pdf)), 2)
        self.assertIn(b'/MediaBox [ 0 0 595.2756 841.8898 ]', pdf)
        respuesta = self.client.post(self.etiquetas_url, {'revision': datos['revision'], 'todos': '1'})
        self.assertEqual(respuesta['Content-Type'], 'application/pdf')
        self.assertTrue(b''.join(respuesta.streaming_content).startswith(b'%PDF'))
        respuesta = self.client.post(self.etiquetas_url, {'revision': datos['revision'], 'seleccion': '{"id":42}'})
        self.assertEqual(respuesta.status_code, 400)

    def test_rechaza_referencias_ajenas_y_detecta_revision_posterior(self):
        seleccion = self.etiquetas()
        revision = datos_retazos(self.opt)['revision']
        self.assertEqual(self.post_etiquetas([]).status_code, 400)
        self.assertEqual(self.post_etiquetas([seleccion[0] + '-AJENA']).status_code, 400)
        self.client.force_login(self.otro)
        self.assertEqual(self.client.get(self.etiquetas_url).status_code, 404)
        self.assertEqual(self.post_etiquetas(seleccion).status_code, 404)
        self.client.force_login(self.usuario)
        _, uso, info = generar_grafico([(20, 20, 1)], 122, 244, 'cm', incluir_png=False)
        persistir_resultado_optimizacion(self.opt, None, info, uso)
        self.assertNotEqual(datos_retazos(self.opt)['revision'], revision)
        self.assertEqual(self.post_etiquetas(seleccion, revision).status_code, 409)
        self.assertTrue(set(self.etiquetas()).isdisjoint(seleccion))

    def test_legado_con_coordenadas_no_infiere_material_ni_espesor(self):
        self.opt.resultado_extra.pop('material_retazos')
        self.opt.espesor_mm = None
        self.opt.save(update_fields=['resultado_extra', 'espesor_mm'])
        respuesta = self.client.get(self.etiquetas_url)
        self.assertEqual(respuesta.context['datos_retazos']['material'], 'No especificado')
        self.assertEqual(respuesta.context['datos_retazos']['espesor'], 'No especificado')
        self.assertContains(respuesta, 'R01')

    def test_legado_con_archivos_y_sin_coordenadas_no_se_recalcula_ni_se_modifica(self):
        self.opt.resultado_extra = {}
        with TemporaryDirectory() as carpeta, self.settings(MEDIA_ROOT=carpeta):
            archivo = BytesIO()
            Image.new('RGB', (180, 110), 'white').save(archivo, format='PNG')
            self.opt.imagen.save('historico.png', ContentFile(archivo.getvalue()), save=False)
            self.opt.pdf.save('emitido.pdf', ContentFile(b'%PDF-emitido'), save=False)
            self.opt.save(update_fields=['imagen', 'pdf', 'resultado_extra'])
            antes = Optimizacion.objects.values().get(pk=self.opt.pk)
            pdf_original = Path(self.opt.pdf.path)
            png_original = Path(self.opt.imagen.path)
            with patch('cutless.services.optimization._regenerar_grafico', side_effect=AssertionError('No recalcular')):
                self.assertContains(self.client.get(self.etiquetas_url), SIN_GEOMETRIA)
                self.assertContains(self.client.get(self.url('resultado')), SIN_GEOMETRIA)
                self.assertIn(SIN_GEOMETRIA, self.client.get(self.url('api_tableros'), {
                    'modo': 'visor', 'presentacion': 'horizontal', 'tablero': 1,
                }).json()['paneles'][0])
                png = self.client.get(self.url('descargar_png'))
                with Image.open(BytesIO(b''.join(png.streaming_content))) as descargado:
                    self.assertEqual(descargado.info['Retazos'], SIN_GEOMETRIA)
                xlsx = self.client.get(self.url('descargar_excel'))
                hoja = load_workbook(BytesIO(xlsx.content))['Retazos']
                self.assertEqual(hoja['D4'].value, SIN_GEOMETRIA)
            self.assertEqual(Optimizacion.objects.values().get(pk=self.opt.pk), antes)
            self.assertEqual(pdf_original.read_bytes(), b'%PDF-emitido')
            self.assertEqual(png_original.read_bytes(), archivo.getvalue())

    def test_registro_ingresado_sin_resultado_persistido_informa_sin_calcular(self):
        opt = Optimizacion.objects.create(usuario=self.usuario, piezas='A,10,20,1',
                                          ancho_tablero=122, alto_tablero=244)
        with patch('cutless.services.optimization._regenerar_grafico', side_effect=AssertionError('No recalcular')):
            for ruta in ('resultado', 'imprimir_plan_corte', 'imprimir_etiquetas'):
                self.assertContains(self.client.get(self.url(ruta, opt.pk)), SIN_GEOMETRIA)
            pdf = self.client.get(self.url('descargar_pdf', opt.pk))
            self.assertTrue(b''.join(pdf.streaming_content).startswith(b'%PDF'))
        opt.refresh_from_db()
        self.assertFalse(opt.resultado_generado)
