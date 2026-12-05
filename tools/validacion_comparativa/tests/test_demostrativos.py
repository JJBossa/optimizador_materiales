"""Verifica decisiones reales, sensibilidad, trazas y archivos de la etapa 2."""
import json
from pathlib import Path
import sys
import unittest

from openpyxl import load_workbook
from PIL import Image

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ/'tools'/'validacion_comparativa'))

from ejecutar_demostrativos import casos_demostrativos, ejecutar, sha

SALIDA = RAIZ/'docs/validacion_comparativa/casos_demostrativos'


class Demostrativos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pares = json.loads((SALIDA/'resultados/resultados_completos.json').read_text())
        cls.trazas = json.loads((SALIDA/'resultados/trazabilidad_decisiones.json').read_text())

    def test_cobertura_y_fallo_favorable_a_ffd(self):
        casos = list(casos_demostrativos())
        self.assertEqual([p['configuracion'] for p in self.pares], casos)
        self.assertEqual(len({c['caso'] for c in casos}), 97)
        self.assertEqual(len({c['conjunto'] for c in casos if c['grupo'] == 'dimensional'}), 40)
        for p in self.pares:
            c = p['configuracion']
            for r in p['resultados'].values():
                self.assertEqual(r['estado'], 'valido')
                self.assertEqual(r['metricas']['colocadas'], c['solicitadas'])
                self.assertEqual(len(r['posiciones']), c['solicitadas'])
                self.assertTrue(r['esperado_cumplido'])
            ffd, cutless = [r['metricas']['tableros'] for r in p['resultados'].values()]
            if c['grupo'] == 'sierra':
                self.assertEqual((ffd, cutless), (3, 2))
            if c['caso'] == 'P300-53-R1':
                self.assertEqual((ffd, cutless), (105, 107))
            if c['caso'] == 'CD-A-alto-+2-R0':
                self.assertEqual((ffd, cutless), (3, 3))

    def test_traza_real_y_determinismo(self):
        for i, par in enumerate(self.pares):
            c = par['configuracion']
            if c['caso'] not in self.trazas:
                continue
            nuevo, traza = ejecutar(c, i)
            self.assertEqual(json.loads(json.dumps(traza)), self.trazas[c['caso']])
            for alg, pasos in traza.items():
                self.assertEqual([p['id'] for p in pasos], 'D1 A1 A2 A3 C1 B1 B2 E1 E2'.split())
                r = nuevo['resultados'][alg]
                self.assertEqual(r['posiciones'], par['resultados'][alg]['posiciones'])
                self.assertTrue(r['determinista'])
                self.assertEqual([m['calentamiento'] for m in r['mediciones']], [True]*5 + [False]*30)
                c1 = pasos[4]
                self.assertEqual(c1['tablero'], 1 if alg == 'FFD' else 2)
                self.assertEqual(c1['consultas'][0]['compatibles'][0]['libre'][:2], [60.3, 0])
                if alg == 'FFD':
                    self.assertNotIn(2, [q['tablero'] for q in c1['consultas']])
                    self.assertIn(2, [q['tablero'] for q in c1['contrafactuales_no_evaluados']])
                else:
                    self.assertEqual(c1['consultas'][1]['restante_cm2'], 9968)

    def test_exportaciones(self):
        m = json.loads((SALIDA/'resultados/manifiesto_integridad.json').read_text())
        for raiz, archivos in ((SALIDA, m['sha256']), (RAIZ, m['scripts_sha256'])):
            for p, hash_ in archivos.items():
                self.assertEqual(sha(raiz/p), hash_, p)
        with Image.open(SALIDA/'evidencias/CD-01-R0_secuencia.gif') as im:
            self.assertEqual(im.n_frames, 9)
        libro = load_workbook(SALIDA/'CASOS_DEMOSTRATIVOS.xlsx', read_only=True)
        try:
            self.assertEqual(len(libro.sheetnames), 15)
            self.assertEqual(libro['Resumen']['B2'].value, 25000)
            self.assertEqual(libro['Impacto económico']['D2'].value, '=Resumen!$B$2')
        finally:
            libro.close()
        texto = (SALIDA/'INFORME_CASOS_DEMOSTRATIVOS.md').read_text()
        for esperado in ('9.968', '14.468', '71,55', '79', '105', '107'):
            self.assertIn(esperado, texto)


if __name__ == '__main__':
    unittest.main()
