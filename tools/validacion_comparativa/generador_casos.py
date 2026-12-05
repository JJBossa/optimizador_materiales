"""Entradas congeladas por semillas y escenarios documentados."""
import math
import random

SEMILLA_BASE = 20261205
# Rangos inclusivos (ancho mínimo/máximo, alto mínimo/máximo), en cm.
FAMILIAS = {
    'pequenas': (6, 22, 8, 28),
    'medianas': (26, 64, 30, 83),
    'grandes': (66, 120, 110, 242),
    'alargadas': (6, 23, 85, 238),
    'mixtas': (8, 120, 10, 242),
}
VOLUMENES = (10, 50, 100, 300, 500)


def conjunto(codigo, grupo, familia, piezas, semilla=None, tablero=(122, 244), sierra=3):
    return dict(conjunto=codigo, grupo=grupo, familia=familia, semilla=semilla,
                material='OSB', unidad='cm', ancho_cm=tablero[0], alto_cm=tablero[1],
                area_tablero_cm2=math.prod(tablero), sierra_mm=sierra, sierra_cm=sierra/10,
                tipos=len(piezas), solicitadas=sum(c for _, _, c in piezas),
                piezas=[dict(orden=i, nombre=chr(64+i), ancho_cm=w, alto_cm=h, cantidad=c)
                        for i, (w, h, c) in enumerate(piezas, 1)])


def principales():
    conjuntos = []
    for n in VOLUMENES:
        for f, (familia, rangos) in enumerate(FAMILIAS.items(), 1):
            for replica in range(1, 7):
                semilla = SEMILLA_BASE + n*100 + f*10 + replica
                rng = random.Random(semilla)
                minimo = max(2, math.ceil(n/100))
                tipos = rng.randint(minimo, min(n, 10 if familia == 'pequenas' else 20))
                cantidades = [1]*tipos
                for _ in range(n-tipos):
                    elegibles = [i for i, c in enumerate(cantidades) if c < 100]
                    cantidades[rng.choice(elegibles)] += 1
                amin, amax, hmin, hmax = rangos
                medidas = rng.sample(range((amax-amin+1)*(hmax-hmin+1)), tipos)
                piezas = [(amin + m//(hmax-hmin+1), hmin + m%(hmax-hmin+1), c)
                          for m, c in zip(medidas, cantidades)]
                conjuntos.append(conjunto(f'P{n:03}-{f}{replica}', 'principal', familia, piezas, semilla))
    firmas = {tuple(sorted((p['ancho_cm'], p['alto_cm'], p['cantidad']) for p in c['piezas']))
              for c in conjuntos}
    if len(firmas) != len(conjuntos):
        raise ValueError('Conjuntos principales duplicados')
    return conjuntos


def casos():
    for c in principales() + [conjunto('RNF03', 'historico', 'referencia',
                                      [(30, 40, 20), (40, 50, 20), (20, 30, 10)])]:
        for rotacion in (False, True):
            yield dict(c, caso=f"{c['conjunto']}-R{int(rotacion)}", rotacion=rotacion,
                       esperado_colocadas=c['solicitadas'],
                       esperado_tableros=3 if c['grupo'] == 'historico' and rotacion else None)
    extremos = [
        ('una', [(37, 63, 1)], False, 3, (122, 244), 1, 1),
        ('completa', [(122, 244, 1)], True, 10, (122, 244), 1, 1),
        ('borde', [(121.99, 243.99, 1)], False, 3, (122, 244), 1, 1),
        ('decimal', [(60.85, 130, 2)], False, 3, (122, 244), 2, 1),
        ('cuadradas', [(60, 60, 8)], True, 3, (122, 244), 8, 1),
        ('estrechas', [(0.1, 244, 10)], True, 3, (122, 244), 10, 1),
        ('solo_girando', [(200, 60, 1)], True, 3, (122, 244), 1, 1),
        ('giro_bloqueado', [(200, 60, 1)], False, 3, (122, 244), 0, 0),
        ('imposible', [(130, 250, 1)], True, 3, (122, 244), 0, 0),
        ('igual_area', [(20, 60, 1), (30, 40, 1), (15, 80, 1)], True, 3, (122, 244), 3, 1),
        ('cantidad_100', [(10, 20, 100)], True, 3, (122, 244), 100, None),
        ('sierra_0', [(60.9, 130, 2)], False, 0, (122, 244), 2, 1),
        ('sierra_3', [(60.9, 130, 2)], False, 3, (122, 244), 2, 2),
        ('sierra_10', [(60.85, 130, 2)], False, 10, (122, 244), 2, 2),
        ('otro_tablero', [(49.75, 60, 2)], False, 3, (100, 180), 2, 1),
        ('limite_2000', [(8+i/10, 10+i/10, 100) for i in range(20)],
         True, 3, (122, 244), 2000, None),
    ]
    for nombre, piezas, rotacion, sierra, tablero, colocadas, tableros in extremos:
        c = conjunto('E-'+nombre, 'extremo', nombre, piezas, tablero=tablero, sierra=sierra)
        yield dict(c, caso=c['conjunto'], rotacion=rotacion,
                   esperado_colocadas=colocadas, esperado_tableros=tableros)
