"""Reorganiza tableros homogéneos sobre copias descartables por intento."""
from collections import Counter
from dataclasses import asdict, dataclass
from itertools import combinations
from math import fsum
from time import perf_counter_ns

from campanas import argumentos, cota
from cutless.packing import (EPS, _normalizar_rects_libres, _subtract_rect, reserva_sierra)
from estrategias import MOTORES_EXPERIMENTO, Solucion
from validador_geometrico import validar

TECNICAS = ('BL1', 'BL2', 'BL3')
ORDENES_BL = ('CutLess', 'lado_mayor', 'BSSF')


@dataclass(frozen=True)
class Presupuesto:
    intentos: int
    ms: int
    iteraciones: int


PRESUPUESTOS = (Presupuesto(10, 100, 2), Presupuesto(50, 500, 3), Presupuesto(100, 1000, 4))


def area(piezas):
    return fsum(p[2] * p[3] for p in piezas)


class LimiteTiempo(Exception):
    pass


class Geometria:
    def __init__(self, caso, limite):
        _, self.w, self.h, self.rotacion, self.sierra, _ = argumentos(caso)
        self.superficie = self.w * self.h
        self.limite = limite
        self.caso = caso

    def comprobar_tiempo(self):
        if perf_counter_ns() >= self.limite:
            raise LimiteTiempo

    def descontar(self, libres, x, y, w, h):
        bw, bh = reserva_sierra(w, h, x, y, self.w, self.h, self.sierra)
        return _normalizar_rects_libres(
            [r for libre in libres for r in _subtract_rect(*libre, x, y, bw, bh)])

    def reconstruir(self, piezas):
        libres = [(0., 0., float(self.w), float(self.h))]
        for x, y, w, h, *_ in piezas:
            self.comprobar_tiempo()
            libres = self.descontar(libres, x, y, w, h)
        return dict(posiciones=list(piezas), free_rects=libres)

    def colocar(self, pieza, tableros, ocupadas):
        *_, wo, ho, nombre = pieza
        orientaciones = [(wo, ho, False)]
        if self.rotacion and wo != ho:
            orientaciones.append((ho, wo, True))
        mejor = None
        for i, tablero in enumerate(tableros):
            self.comprobar_tiempo()
            if ocupadas[i] + wo * ho > self.superficie + EPS:
                continue
            for w, h, rotada in orientaciones:
                for x, y, fw, fh in tablero['free_rects']:
                    if x + w > self.w + EPS or y + h > self.h + EPS:
                        continue
                    bw, bh = reserva_sierra(w, h, x, y, self.w, self.h, self.sierra)
                    if bw <= fw + EPS and bh <= fh + EPS:
                        clave = (self.superficie - ocupadas[i] - wo * ho, rotada, i,
                                 fw - bw, fh - bh, y, x)
                        if mejor is None or clave < mejor[0]:
                            mejor = (clave, i, (x, y, w, h, rotada, wo, ho, nombre))
        if mejor is None:
            return False
        _, indice, posicion = mejor
        tablero = tableros[indice]
        tableros[indice] = dict(posiciones=[*tablero['posiciones'], posicion],
                                free_rects=self.descontar(tablero['free_rects'], *posicion[:4]))
        ocupadas[indice] += wo * ho
        return True


def reinsercion(tableros, usadas, donor, geometria, orden):
    restantes = [t for i, t in enumerate(tableros) if i != donor]
    areas = [a for i, a in enumerate(usadas) if i != donor]
    piezas = sorted(tableros[donor]['posiciones'], key=orden, reverse=True)
    for pieza in piezas:
        if not geometria.colocar(pieza, restantes, areas):
            return None
    return restantes


def intercambio(tableros, usadas, donor, receptor, i, j, geometria):
    piezas_a = list(tableros[donor]['posiciones'])
    piezas_b = list(tableros[receptor]['posiciones'])
    a, b = piezas_a.pop(i), piezas_b.pop(j)
    copia = list(tableros)
    copia[donor], copia[receptor] = geometria.reconstruir(piezas_a), geometria.reconstruir(piezas_b)
    reemplazos = list(usadas)
    for idx, pieza in ((donor, b), (receptor, a)):
        tablero = [copia[idx]]
        superficie = [area(tablero[0]['posiciones'])]
        if not geometria.colocar(pieza, tablero, superficie):
            return None, 'intercambio_no_cabe'
        copia[idx], reemplazos[idx] = tablero[0], superficie[0]
    reorganizada = reinsercion(copia, reemplazos, donor, geometria, lambda p: p[2] * p[3])
    return reorganizada, 'evacuacion_posterior_no_cabe'


def reempaquetar(caso, tableros, seleccion, orden):
    piezas = Counter(p[5:] for i in seleccion for p in tableros[i]['posiciones'])
    _, ancho, alto, rotacion, sierra, _ = argumentos(caso)
    entrada = [(w, h, n) for (w, h, _), n in piezas.items()]
    nombres = [nombre for _, _, nombre in piezas]
    nuevos, _, info = MOTORES_EXPERIMENTO[orden](entrada, ancho, alto, rotacion, sierra, nombres)
    if info['piezas_no_colocadas'] or len(nuevos) >= len(seleccion):
        return None
    return [t for i, t in enumerate(tableros) if i not in seleccion] + nuevos


def propuestas(tecnica, tableros, usadas, orden, geometria, menor):
    if tecnica == 'BL1':
        for donor in menor:
            for criterio in ('area', 'lado_mayor'):
                clave = (lambda p: p[2] * p[3]) if criterio == 'area' else (lambda p: max(p[2:4]))
                yield dict(tableros=[donor+1], criterio=criterio), (
                    lambda: (reinsercion(tableros, usadas, donor, geometria, clave),
                             'reinsercion_no_cabe'))
    elif tecnica == 'BL2':
        for donor in menor[:12]:
            for receptor in (i for i in menor[:12] if i != donor):
                a = tableros[donor]['posiciones']
                b = tableros[receptor]['posiciones']
                for i in sorted(range(len(a)), key=lambda k: -(a[k][2] * a[k][3]))[:3]:
                    for j in sorted(range(len(b)), key=lambda k: b[k][2] * b[k][3])[:3]:
                        if a[i][5:] == b[j][5:]:
                            continue
                        detalle = dict(tableros=[donor+1, receptor+1], piezas=[i+1, j+1],
                                       inventario=[a[i][5:], b[j][5:]])
                        yield detalle, lambda: intercambio(tableros, usadas, donor, receptor, i, j, geometria)
    else:
        # Intercala tamaños de grupo para que incluso el presupuesto mínimo examine varios.
        grupos = [iter(combinations(menor[:8], n)) for n in (2, 3, 4)]
        while grupos:
            vivos = []
            for grupos_n in grupos:
                seleccion = next(grupos_n, None)
                if seleccion is None:
                    continue
                vivos.append(grupos_n)
                piezas = sum(len(tableros[i]['posiciones']) for i in seleccion)
                seleccionados = dict(tableros=[i+1 for i in seleccion], piezas=piezas)
                if piezas > 180:
                    yield seleccionados, lambda: (None, 'grupo_supera_180_piezas')
                elif fsum(usadas[i] for i in seleccion) > (len(seleccion)-1) * geometria.superficie + EPS:
                    yield seleccionados, lambda: (None, 'cota_nominal_del_grupo')
                else:
                    for criterio in orden:
                        yield dict(seleccionados, criterio=criterio), (
                            lambda: (reempaquetar(caso=geometria.caso, tableros=tableros,
                                                 seleccion=seleccion, orden=criterio),
                                     'reempaquetado_sin_reduccion'))
            grupos = vivos


def resultado_local(caso, tableros):
    cantidad = sum(len(t['posiciones']) for t in tableros)
    usada = fsum(area(t['posiciones']) for t in tableros)
    disponible = len(tableros) * caso['ancho_cm'] * caso['alto_cm']
    info = dict(num_tableros=len(tableros), num_piezas_colocadas=cantidad,
                num_piezas_solicitadas=caso['solicitadas'], area_usada_total=usada,
                area_total_disponible=disponible, desperdicio_total=disponible-usada,
                piezas_no_colocadas=[])
    return tableros, round(100 * usada / disponible, 2) if disponible else 0, info


def buscar(caso, inicial, tecnica, presupuesto, trazar=False):
    inicio = perf_counter_ns()
    geometria = Geometria(caso, inicio + presupuesto.ms * 1_000_000)
    inferior = cota(caso)
    actual = inicial
    razones = Counter()
    eventos = []
    intentos = aceptados = validacion_ns = rondas = 0
    parada = 'entrada_incompleta_o_invalida'
    if actual.completa_valida:
        for ronda in range(1, presupuesto.iteraciones + 1):
            if actual.cantidad <= inferior:
                parada = 'cota_nominal'
                break
            rondas = ronda
            tableros = actual.resultado[0]
            usadas = [area(t['posiciones']) for t in tableros]
            menor = sorted(range(len(tableros)), key=lambda i: (usadas[i], i))
            parada = 'sin_candidatos'
            for detalle, proponer in propuestas(tecnica, tableros, usadas, ORDENES_BL, geometria, menor):
                if intentos >= presupuesto.intentos:
                    parada = 'limite_candidatos'
                    break
                if perf_counter_ns() >= geometria.limite:
                    parada = 'limite_tiempo'
                    break
                intentos += 1
                anterior = actual.cantidad
                cantidad_propuesta = None
                try:
                    reorganizado, motivo = proponer()
                    geometria.comprobar_tiempo()
                    if reorganizado is not None:
                        cantidad_propuesta = len(reorganizado)
                        resultado = resultado_local(caso, reorganizado)
                        t = perf_counter_ns()
                        metrica = validar(caso, *resultado)[0]
                        validacion_ns += perf_counter_ns() - t
                        geometria.comprobar_tiempo()
                        if metrica['geometria_valida'] and metrica['completa'] and len(reorganizado) < anterior:
                            aceptados += 1
                            actual = Solucion(tecnica, resultado, metrica, 0, 0, 0)
                            motivo = 'aceptado'
                        else:
                            motivo = 'validacion_o_reduccion_fallida'
                except LimiteTiempo:
                    motivo = 'limite_tiempo'
                razones[motivo] += 1
                if trazar:
                    eventos.append(dict(detalle, intento=intentos, ronda=ronda, motivo=motivo,
                                        tableros_antes=anterior, tableros_propuestos=cantidad_propuesta,
                                        tableros_despues=actual.cantidad))
                if motivo in ('aceptado', 'limite_tiempo'):
                    parada = motivo
                    break
            if parada != 'aceptado':
                break
        else:
            parada = 'cota_nominal' if actual.cantidad <= inferior else 'limite_iteraciones'
    total_ns = perf_counter_ns() - inicio
    registro = dict(presupuesto=asdict(presupuesto), intentos=intentos, iteraciones=rondas,
                    aceptados=aceptados, rechazados=intentos-aceptados, razones=dict(razones),
                    parada=parada, total_ns=total_ns, validacion_ns=validacion_ns, eventos=eventos)
    return actual, registro
