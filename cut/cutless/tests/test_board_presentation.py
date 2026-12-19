from copy import deepcopy

from django.test import SimpleTestCase

from cutless.services.board_presentation import preparar_plano_horizontal, rotulo_retazo
from cutless.templatetags.medidas import rotulo_plano


class PlanoHorizontalTests(SimpleTestCase):
    def setUp(self):
        self.vista = {
            'ancho': 122, 'alto': 244,
            'catalogo': [{'numero': 4, 'nombre': 'Puerta', 'ancho': 40, 'alto': 120}],
            'piezas': [{'x': 10, 'y': 20, 'ancho': 40, 'alto': 120,
                        'numero': 4, 'nombre': 'Puerta', 'color': '#4558E7'}],
        }

    def test_gira_geometria_sin_mutar_datos_ni_medidas_solicitadas(self):
        antes = deepcopy(self.vista)
        plano = preparar_plano_horizontal(self.vista, 'cm', .3)
        self.assertEqual((plano['ancho'], plano['alto']), (244, 122))
        pieza = plano['piezas'][0]
        self.assertEqual((pieza['x'], pieza['y'], pieza['ancho'], pieza['alto']), (104, 10, 120, 40))
        self.assertEqual((pieza['medida_ancho'], pieza['medida_alto']), (40, 120))
        self.assertEqual(pieza['numero'], 4)
        self.assertEqual(self.vista, antes)

    def test_complemento_no_solapa_piezas_y_conserva_area_sin_sierra(self):
        plano = preparar_plano_horizontal(self.vista, 'cm', 0)
        rects = plano['piezas'] + plano['sobrantes']
        self.assertAlmostEqual(sum(r['ancho'] * r['alto'] for r in rects), 122 * 244)
        for i, a in enumerate(rects):
            for b in rects[i+1:]:
                overlap_x = min(a['x']+a['ancho'], b['x']+b['ancho'])-max(a['x'], b['x'])
                overlap_y = min(a['y']+a['alto'], b['y']+b['alto'])-max(a['y'], b['y'])
                self.assertTrue(overlap_x <= 1e-7 or overlap_y <= 1e-7)

    def test_no_gira_tablero_ya_horizontal_y_convierte_solo_textos(self):
        self.vista.update(ancho=244, alto=122)
        self.vista['piezas'][0].update(ancho=120, alto=40)
        plano = preparar_plano_horizontal(self.vista, 'm', .3)
        self.assertEqual(plano['piezas'][0]['x'], 10)
        self.assertEqual(plano['piezas'][0]['medida_ancho'], .4)
        self.assertEqual(plano['cota_ancho'], 2.44)

    def test_ranura_de_sierra_no_se_anuncia_como_sobrante(self):
        self.vista['piezas'][0].update(x=0, y=0, ancho=121.7, alto=244)
        plano = preparar_plano_horizontal(self.vista, 'cm', .3)
        self.assertEqual(plano['sobrantes'], [])

    def test_resultado_antiguo_no_inventa_coordenadas(self):
        self.assertIsNone(preparar_plano_horizontal(None, 'cm', .3))

    def test_pieza_pequena_muestra_referencia_mayor_sin_descripcion(self):
        self.vista['catalogo'].append(dict(numero=3,nombre='Pequeña',ancho=10,alto=10))
        self.vista['piezas'].append(dict(numero=3,nombre='Pequeña',color='#4558E7',
            x=0,y=0,ancho=10,alto=10))
        plano = preparar_plano_horizontal(self.vista, 'cm', .3)
        self.assertTrue(plano['piezas'][0]['texto_detallado'])
        pequena = plano['piezas'][1]
        self.assertFalse(pequena['texto_detallado'])
        self.assertGreater(pequena['texto_referencia'], pequena['texto'])

    def test_sobrante_estrecho_con_referencia_compacta(self):
        self.vista['piezas'][0].update(x=0,y=0,ancho=112,alto=244)
        plano = preparar_plano_horizontal(self.vista,'cm',.3)
        self.assertTrue(plano['sobrantes'])
        resto, = plano['sobrantes']
        self.assertEqual(resto['referencia'], 'R01')
        self.assertGreater(resto['texto_referencia'], 0)
        self.assertLess(resto['texto_referencia'], resto['alto'])
        self.assertEqual(rotulo_plano(resto, plano)['medidas'], 0)
        self.assertEqual(resto['medidas_plano'], '244 × 9,7 cm')

    def test_rotulo_detallado_se_gira_si_solo_cabe_en_vertical(self):
        resto = dict(ancho=27, alto=110, medidas_plano='27 × 110 cm',
                     girar_referencia=True, texto_referencia=5)
        rotulo = rotulo_retazo(resto, escala=1.15, minimo=9, maximo=12)
        self.assertTrue(rotulo['girar'])
        self.assertGreaterEqual(rotulo['medidas'] * 1.15, 9)
        self.assertGreater(rotulo['referencia'], rotulo['medidas'])
        self.assertEqual(rotulo_retazo(resto, escala=.7, minimo=9, maximo=12)['medidas'], 0)

    def test_rotulo_usa_la_unidad_guardada_y_formato_compacto(self):
        self.vista['piezas'][0].update(x=0, y=0, ancho=60, alto=244)
        for unidad, esperado in (
            ('cm', '244 × 61,7 cm'), ('mm', '2440 × 617 mm'), ('m', '2,44 × 0,617 m'),
            ('in', '96,063 × 24,291 in'), ('ft', '8,0052 × 2,0243 ft'),
        ):
            with self.subTest(unidad=unidad):
                plano = preparar_plano_horizontal(self.vista, unidad, .3)
                resto, = plano['sobrantes']
                rotulo = rotulo_plano(resto, plano, solo_impresion=True)
                self.assertEqual(resto['medidas_plano'], esperado)
                self.assertFalse(rotulo['girar'])
                self.assertGreater(rotulo['medidas'], 0)

    def test_svg_conserva_detalle_en_title_y_recorta_etiquetas(self):
        from django.template.loader import render_to_string
        from xml.etree import ElementTree as ET
        self.vista['catalogo'][0].update(ancho=10,alto=10)
        self.vista['piezas'][0].update(ancho=10,alto=10)
        plano = preparar_plano_horizontal(self.vista,'cm',.3)
        html = render_to_string('cutless/includes/board-drawing.html',
            dict(item=dict(numero=1,plano=plano),unidad_medida='cm'))
        root = ET.fromstring(html.strip())
        ns={'s':'http://www.w3.org/2000/svg'}
        self.assertTrue(any('Puerta' in ''.join(t.itertext()) for t in root.findall('.//s:title',ns)))
        labels=root.findall('.//s:text',ns)
        self.assertTrue(any(''.join(t.itertext())=='P4' and t.get('clip-path') for t in labels))
        self.assertFalse(any('Puerta' in ''.join(t.itertext()) for t in labels))

    def test_sobrante_descontando_reserva_antes_de_girar(self):
        self.vista['piezas'][0].update(x=0, y=0, ancho=100, alto=244)
        for sierra in (0, .3, 1):
            with self.subTest(sierra=sierra):
                plano = preparar_plano_horizontal(self.vista, 'mm', sierra)
                resto, = plano['sobrantes']
                self.assertEqual(resto['y'], 100 + sierra)
                self.assertAlmostEqual(resto['medida_alto'], 10 * (22 - sierra))
                self.assertAlmostEqual(plano['area_reservada_sierra_cm2'], 244 * sierra)
                self.assertAlmostEqual(plano['area_sobrante_cm2'], 244 * (22 - sierra))
