"""Contratos experimentales independientes de Django y de bases de datos."""
from copy import deepcopy
import unittest

from busqueda import PRESUPUESTOS, TECNICAS, Presupuesto, buscar
from campanas import catalogo, configuraciones, cota
from estrategias import M3, M7, ejecutar_motor, firma_solucion, multiestrategia
from generador_casos import conjunto
from validador_geometrico import validar


def caso(piezas, tablero=(100, 100), rotacion=False, sierra=3):
    return list(configuraciones(conjunto('test', 'prueba', 'fija', piezas,
                                        tablero=tablero, sierra=sierra)))[int(rotacion)]


class Opt01(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entradas = catalogo()
        cls.por_id = {c['caso']: c for c in cls.entradas if c['campana'] == 'calibracion'}

    def test_catalogo_disjunto(self):
        grupos = {g: {c['firma_inventario'] for c in self.entradas if c['campana'] == g}
                  for g in ('principal', 'segunda', 'escenarios', 'calibracion', 'independiente')}
        self.assertEqual(len(grupos['independiente']), 150)
        self.assertEqual(len(grupos['calibracion']), 25)
        for grupo in ('independiente', 'calibracion'):
            for otro in grupos.keys() - {grupo}:
                self.assertFalse(grupos[grupo] & grupos[otro])

    def test_variantes_deterministas_y_validas(self):
        for entrada in (self.por_id['CAL050-41-R0'], self.por_id['CAL050-41-R1'],
                        caso([(60.85, 130, 2)], (122, 244))):
            for v in M7:
                with self.subTest(caso=entrada['caso'], variante=v):
                    primera = ejecutar_motor(entrada, v)
                    segunda = ejecutar_motor(entrada, v)
                    self.assertTrue(primera.completa_valida)
                    self.assertEqual(firma_solucion(primera), firma_solucion(segunda))

    def test_cota_decimal_y_tolerancia(self):
        entrada = caso([(60.85, 130, 2)], (122, 244))
        self.assertEqual(cota(entrada), 1)
        self.assertEqual(cota(caso([(.1, .2, 3)], (.3, .2))), 1)
        for variante in M7:
            self.assertEqual(ejecutar_motor(entrada, variante).cantidad, 1)

    def test_cota_no_garantiza_factibilidad(self):
        entrada = caso([(60.9, 130, 2)], (122, 244))
        ganador, evaluados, _ = multiestrategia(entrada, M7, True)
        self.assertEqual(cota(entrada), 1)
        self.assertEqual(ganador.cantidad, 2)
        self.assertEqual(tuple(evaluados), M7)

    def test_empate_conserva_original_y_anticipada(self):
        entrada = caso([(100, 100, 1)])
        for variantes in (M3, M7):
            for anticipada in (False, True):
                ganador, evaluados, _ = multiestrategia(entrada, variantes, anticipada)
                self.assertIs(ganador, evaluados['CutLess'])
                self.assertEqual(len(evaluados), 1 if anticipada else len(variantes))

    def test_omisiones_y_giro(self):
        for giro in (False, True):
            entrada = caso([(140, 50, 1), (150, 210, 1)], (122, 244), giro)
            ganador, evaluados, _ = multiestrategia(entrada, M7, True)
            self.assertIs(ganador, evaluados['CutLess'])
            self.assertFalse(ganador.completa_valida)
            for solucion in evaluados.values():
                self.assertTrue(solucion.metrica['geometria_valida'])
                self.assertEqual(solucion.metrica['omitidas'], 1 if giro else 2)
            for tecnica in TECNICAS:
                final, registro = buscar(entrada, ganador, tecnica, PRESUPUESTOS[0])
                self.assertIs(final, ganador)
                self.assertEqual(registro['intentos'], 0)

    def test_reversion_completa_con_intentos_fallidos(self):
        entrada = caso([(60.9, 130, 2)], (122, 244))
        inicial = ejecutar_motor(entrada, 'CutLess')
        instantanea = deepcopy(inicial.resultado)
        for tecnica in ('BL1', 'BL3'):
            final, registro = buscar(entrada, inicial, tecnica, PRESUPUESTOS[0], trazar=True)
            self.assertGreater(registro['rechazados'], 0)
            self.assertTrue(all(e['tableros_antes'] == e['tableros_despues'] for e in registro['eventos']))
            self.assertIs(final, inicial)
            self.assertEqual(inicial.resultado, instantanea)
        entrada = caso([(65, 120, 1), (70, 125, 1)], (122, 244))
        inicial = ejecutar_motor(entrada, 'CutLess')
        instantanea = deepcopy(inicial.resultado)
        final, registro = buscar(entrada, inicial, 'BL2', PRESUPUESTOS[0], trazar=True)
        self.assertGreater(registro['rechazados'], 0)
        self.assertIs(final, inicial)
        self.assertEqual(inicial.resultado, instantanea)

    def test_mejora_de_cada_busqueda_y_limites(self):
        for tecnica, id_caso in [('BL1', 'CAL010-41-R0'), ('BL2', 'CAL050-51-R0'),
                                 ('BL3', 'CAL050-41-R0')]:
            with self.subTest(tecnica=tecnica):
                entrada = self.por_id[id_caso]
                inicial = ejecutar_motor(entrada, 'CutLess')
                copia = deepcopy(inicial.resultado)
                final, traza = buscar(entrada, inicial, tecnica, Presupuesto(50, 3000, 3), trazar=True)
                repetida, _ = buscar(entrada, inicial, tecnica, Presupuesto(50, 3000, 3))
                self.assertEqual(firma_solucion(final), firma_solucion(repetida))
                self.assertTrue(validar(entrada, *final.resultado)[0]['geometria_valida'])
                self.assertTrue(final.completa_valida)
                self.assertEqual(inicial.resultado, copia)
                self.assertEqual(inicial.cantidad - final.cantidad, traza['aceptados'])
                self.assertGreater(traza['aceptados'], 0)
                self.assertLessEqual(traza['intentos'], 50)
                self.assertLessEqual(traza['iteraciones'], 3)
                self.assertEqual(traza['aceptados'] + traza['rechazados'], traza['intentos'])

    def test_expiracion_conserva_solucion(self):
        entrada = self.por_id['CAL050-41-R0']
        inicial = ejecutar_motor(entrada, 'CutLess')
        final, registro = buscar(entrada, inicial, 'BL3', Presupuesto(50, 0, 3))
        self.assertIs(final, inicial)
        self.assertEqual(registro['intentos'], 0)
        self.assertEqual(registro['parada'], 'limite_tiempo')

    def test_coinciden_modalidades_y_combinacion_no_empeora(self):
        for entrada in (self.por_id['CAL050-41-R0'], self.por_id['CAL010-41-R1']):
            inicial = ejecutar_motor(entrada, 'CutLess')
            for grupo in (M3, M7):
                completa, _, _ = multiestrategia(entrada, grupo, False)
                temprana, _, _ = multiestrategia(entrada, grupo, True)
                self.assertEqual(firma_solucion(completa), firma_solucion(temprana))
                self.assertLessEqual(completa.cantidad, inicial.cantidad)
                final, _ = buscar(entrada, completa, 'BL3', PRESUPUESTOS[1])
                self.assertLessEqual(final.cantidad, completa.cantidad)


if __name__ == '__main__':
    unittest.main()
