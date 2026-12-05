import collections
import csv
import hashlib
import json
from pathlib import Path
import sys
import unittest

from openpyxl import load_workbook

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / 'tools' / 'validacion_comparativa'))

from ejecutar_validacion import PACKING_SHA, optimizar_corte, ffd_2d, resumen_tiempos
from generador_casos import casos, principales
from metricas import agrupar, comparar
from validador_geometrico import validar

ENTREGA = RAIZ / 'docs' / 'validacion_comparativa'
DATOS = ENTREGA / 'resultados'


class Validacion(unittest.TestCase):
    def test_generacion_y_limites(self):
        generados = principales()
        self.assertEqual(generados, principales())
        self.assertEqual(len(generados), 150)
        self.assertEqual(len({c['semilla'] for c in generados}), 150)
        self.assertEqual(set(collections.Counter((c['solicitadas'], c['familia'])
                                                 for c in generados).values()), {6})
        firmas = set()
        for c in generados:
            firma = tuple(sorted((p['ancho_cm'], p['alto_cm'], p['cantidad']) for p in c['piezas']))
            self.assertNotIn(firma, firmas)
            firmas.add(firma)
            self.assertEqual(sum(cantidad for _, _, cantidad in firma), c['solicitadas'])
            self.assertLessEqual(len(firma), 20)
            self.assertTrue(all(.1 <= w <= 122 and .1 <= h <= 244 and 1 <= n <= 100 for w, h, n in firma))

    def test_equivalencia_en_tablero_unico_y_extremos(self):
        for caso in casos():
            if (caso['grupo'] != 'extremo' or caso['esperado_tableros'] is None
                    or caso['esperado_tableros'] > 1):
                continue
            with self.subTest(caso=caso['caso']):
                piezas = [(p['ancho_cm'], p['alto_cm'], p['cantidad']) for p in caso['piezas']]
                args = (piezas, caso['ancho_cm'], caso['alto_cm'], caso['rotacion'],
                        caso['sierra_cm'], [p['nombre'] for p in caso['piezas']])
                original = optimizar_corte(*args)
                self.assertEqual(ffd_2d(*args), original)
                m, *_ = validar(caso, *original)
                self.assertTrue(m['geometria_valida'])
                self.assertEqual(m['colocadas'], caso['esperado_colocadas'])
                self.assertEqual(m['tableros'], caso['esperado_tableros'])

    def test_validador_detecta_solapamiento_y_recuento(self):
        caso = next(c for c in casos() if c['caso'] == 'E-decimal')
        r = optimizar_corte([(60.85, 130, 2)], 122, 244, False, .3, ['A'])
        r[0][0]['posiciones'][1] = r[0][0]['posiciones'][0]
        m, *_ = validar(caso, *r)
        self.assertFalse(m['geometria_valida'])
        self.assertTrue(any('Superposición' in e for e in m['errores']))
        r[0][0]['posiciones'].pop()
        m, *_ = validar(caso, *r)
        self.assertIn('Inventario de piezas incorrecto', m['errores'])

    def test_metricas_tiempo(self):
        s = resumen_tiempos([1, 2, 3, 4, 5, 6, 7])
        self.assertEqual((s['min_ns'], s['max_ns'], s['media_ns'], s['mediana_ns']), (1, 7, 4, 4))
        self.assertAlmostEqual(s['p95_ns'], 6.7)


class Evidencias(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pares = json.loads((DATOS/'resultados_completos.json').read_text())
        cls.comparaciones = [comparar(p) for p in cls.pares]

    def test_cobertura_y_tiempos(self):
        self.assertEqual([p['configuracion'] for p in self.pares], list(casos()))
        self.assertEqual(len(self.pares), 318)
        for p in self.pares:
            for r in p['resultados'].values():
                c = p['configuracion']
                self.assertTrue(r['esperado_cumplido'], c['caso'])
                self.assertTrue(r['metricas']['geometria_valida'], c['caso'])
                self.assertTrue(r['determinista'], c['caso'])
                self.assertEqual(len(r['posiciones']), r['metricas']['colocadas'])
                self.assertEqual(len(r['tableros']), r['metricas']['tableros'])
                self.assertEqual(sum(t['piezas'] for t in r['tableros']), len(r['posiciones']))
                self.assertEqual(len(r['mediciones']), {'principal': 8, 'historico': 21,
                                                        'extremo': 2}[c['grupo']])
                self.assertTrue(r['mediciones'][0]['calentamiento'])
                self.assertTrue(all(m['tiempo_ns'] > 0 and not m['error'] for m in r['mediciones']))
                if c['grupo'] == 'principal':
                    self.assertTrue(r['metricas']['completa'])

    def test_clasificacion_y_publicaciones(self):
        resumen = next(agrupar(self.comparaciones))
        self.assertEqual((resumen['victorias_CutLess'], resumen['empates'], resumen['victorias_FFD']),
                         (6, 293, 1))
        self.assertEqual((resumen['tableros_FFD'], resumen['tableros_CutLess']), (17726, 17711))
        self.assertEqual(resumen['ahorro_tableros'], 15)
        derrota = next(p for p in self.comparaciones if p['ganador'] == 'FFD')
        self.assertLess(derrota['ahorro_pct'], 0)
        with (DATOS/'comparacion_por_caso.csv').open(encoding='utf-8-sig', newline='') as archivo:
            csv_filas = list(csv.DictReader(archivo))
        self.assertEqual([f['caso'] for f in csv_filas], [p['caso'] for p in self.comparaciones])
        self.assertEqual([f['ganador'] for f in csv_filas], [p['ganador'] for p in self.comparaciones])
        informe = (ENTREGA/'INFORME_VALIDACION_COMPARATIVA.md').read_text()
        defensa = (ENTREGA/'RESUMEN_DEFENSA.md').read_text()
        for valor in ('17.726', '17.711', '293'):
            self.assertIn(valor, informe)
            self.assertIn(valor, defensa)

    def test_excel_y_manifiesto(self):
        libro = load_workbook(ENTREGA/'DATOS_EXPERIMENTALES.xlsx', read_only=True)
        try:
            self.assertEqual(len(libro.sheetnames), 15)
            self.assertEqual(libro['Configuración experimental']['B3'].value, 25000)
            self.assertEqual(libro['Análisis económico']['G2'].value, '=D2*E2')
            self.assertEqual(libro['Comparación por caso'].max_row, 319)
            self.assertEqual(libro['Resumen general']['C17'].data_type, 'f')
        finally:
            libro.close()
        manifiesto = json.loads((DATOS/'manifiesto_integridad.json').read_text())
        for base, huellas in ((ENTREGA, manifiesto['sha256']), (RAIZ, manifiesto['scripts_sha256'])):
            for archivo, sha in huellas.items():
                with (base/archivo).open('rb') as entrada:
                    self.assertEqual(hashlib.file_digest(entrada, 'sha256').hexdigest(), sha, archivo)
        self.assertEqual(hashlib.sha256((RAIZ/'cut/cutless/packing.py').read_bytes()).hexdigest(), PACKING_SHA)


if __name__ == '__main__':
    unittest.main()
