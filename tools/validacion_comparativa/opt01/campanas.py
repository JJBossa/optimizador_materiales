"""Entradas reproducibles y comprobación estructural de la evidencia histórica."""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
from pathlib import Path
import random
import sys

HERRAMIENTAS = Path(__file__).resolve().parent.parent
RAIZ = HERRAMIENTAS.parents[1]
sys.path[:0] = [str(HERRAMIENTAS), str(RAIZ / 'cut')]

from ejecutar_demostrativos import casos_demostrativos
from ejecutar_validacion import MOTORES, json_escribir
from generador_casos import FAMILIAS, VOLUMENES, casos, conjunto
from validador_geometrico import validar

HISTORICO = RAIZ / 'docs/validacion_comparativa'
BASE = '2f89c9a424ee57e2024f02743a96bb64ed00dae1'


def argumentos(caso):
    piezas = [(p['ancho_cm'], p['alto_cm'], p['cantidad']) for p in caso['piezas']]
    nombres = [p['nombre'] for p in caso['piezas']]
    return piezas, caso['ancho_cm'], caso['alto_cm'], caso['rotacion'], caso['sierra_cm'], nombres


def cota(caso):
    """Techo nominal para un único formato de tablero, con decimales exactos."""
    area = sum(Decimal(str(w)) * Decimal(str(h)) * n for w, h, n in argumentos(caso)[0])
    tablero = Decimal(str(caso['ancho_cm'])) * Decimal(str(caso['alto_cm']))
    return int((area / tablero).to_integral_value(rounding=ROUND_CEILING))


def firma_piezas(caso):
    cantidades = Counter()
    for p in caso['piezas']:
        cantidades[p['ancho_cm'], p['alto_cm']] += p['cantidad']
    return tuple(sorted((w, h, n) for (w, h), n in cantidades.items()))


def huella(valor):
    serializado = json.dumps(valor, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(serializado.encode()).hexdigest()


def configuraciones(c):
    for rotacion in (False, True):
        yield dict(c, caso=f"{c['conjunto']}-R{int(rotacion)}", rotacion=rotacion,
                   esperado_colocadas=c['solicitadas'], esperado_tableros=None)


def sinteticos(grupo, replicas, semilla_base, usados):
    for volumen in VOLUMENES:
        for f, (familia, rangos) in enumerate(FAMILIAS.items(), 1):
            for replica in range(1, replicas + 1):
                semilla = semilla_base + volumen * 100 + f * 10 + replica
                rng = random.Random(semilla)
                minimo = max(2, (volumen + 99) // 100)
                tipos = rng.randint(minimo, min(volumen, 10 if familia == 'pequenas' else 20))
                cantidades = [1] * tipos
                for _ in range(volumen - tipos):
                    elegibles = [i for i, cantidad in enumerate(cantidades) if cantidad < 100]
                    cantidades[rng.choice(elegibles)] += 1
                amin, amax, hmin, hmax = rangos
                medidas = rng.sample(range((amax - amin + 1) * (hmax - hmin + 1)), tipos)
                piezas = [(amin + m // (hmax - hmin + 1), hmin + m % (hmax - hmin + 1), n)
                          for m, n in zip(medidas, cantidades)]
                prefijo = 'CAL' if grupo == 'calibracion' else 'IND'
                entrada = conjunto(f'{prefijo}{volumen:03}-{f}{replica}', grupo, familia, piezas, semilla)
                firma = firma_piezas(entrada)
                if firma in usados:
                    raise ValueError(f'Conjunto duplicado {entrada["conjunto"]}')
                usados.add(firma)
                yield from configuraciones(entrada)


def catalogo():
    historicos = list(casos())
    segunda = list(casos_demostrativos())
    usados = {firma_piezas(c) for c in historicos + segunda}
    catalogo = []
    vistos = {}
    for grupo, entradas in (
        ('principal', (c for c in historicos if c['grupo'] == 'principal')),
        ('escenarios', (c for c in historicos if c['grupo'] != 'principal')),
        ('segunda', segunda),
        ('calibracion', sinteticos('calibracion', 1, 30710413, usados)),
        ('independiente', sinteticos('independiente', 6, 40822317, usados)),
        ('escala', (c for n in (1000, 2000) for c in configuraciones(conjunto(
            f'ESC{n}', 'escala', 'mixtas',
            [(15 + i * 3.17, 27 + (i * 13) % 110, n // 20) for i in range(20)])))),
    ):
        for caso in entradas:
            firma = (firma_piezas(caso), caso['ancho_cm'], caso['alto_cm'],
                     caso['sierra_cm'], caso['rotacion'])
            registro = dict(caso, campana=grupo, repetido_de=vistos.get(firma),
                            firma_inventario=huella(firma[0]), cota_nominal=cota(caso))
            vistos.setdefault(firma, f'{grupo}/{caso["caso"]}')
            catalogo.append(registro)
    return catalogo


def reproducir(destino):
    fuentes = [
        ('campana_original', HISTORICO / 'resultados/resultados_completos.json', list(casos())),
        ('segunda', HISTORICO / 'casos_demostrativos/resultados/resultados_completos.json',
         list(casos_demostrativos())),
    ]
    filas = []
    diferencias = []
    for grupo, ruta, entradas in fuentes:
        publicados = {p['configuracion']['caso']: p for p in json.loads(ruta.read_text())}
        if len(publicados) != len(entradas) or publicados.keys() != {c['caso'] for c in entradas}:
            raise ValueError(f'Identificadores distintos en {grupo}')
        for caso in entradas:
            anterior = publicados[caso['caso']]
            if caso != anterior['configuracion']:
                diferencias.append(dict(caso=caso['caso'], campo='configuracion', campana=grupo))
            for nombre, motor in MOTORES.items():
                metricas, tableros, posiciones, omitidas = validar(caso, *motor(*argumentos(caso)))
                estado = ('invalido' if not metricas['geometria_valida'] else
                          'valido' if metricas['completa'] else 'incompleto')
                observado = dict(metricas=metricas, tableros=tableros, posiciones=posiciones,
                                 piezas_omitidas=omitidas, estado=estado)
                esperado = anterior['resultados'][nombre]
                campos = [k for k in observado if observado[k] != esperado[k]]
                if campos:
                    diferencias.append(dict(caso=caso['caso'], algoritmo=nombre, campana=grupo,
                                             campos=campos, tableros=metricas['tableros'],
                                             tableros_publicados=esperado['metricas']['tableros']))
                filas.append(dict(campana=grupo, grupo=caso['grupo'], caso=caso['caso'], algoritmo=nombre,
                                  coincide=not campos and caso == anterior['configuracion'],
                                  huella_observada=huella(observado),
                                  huella_publicada=huella({k: esperado[k] for k in observado}),
                                  tableros=metricas['tableros'], estado=estado))
    principal = [f for f in filas if f['grupo'] == 'principal' and f['campana'] == 'campana_original']
    ffd, cutless = ([f['tableros'] for f in principal if f['algoritmo'] == nombre]
                    for nombre in MOTORES)
    balance = dict(ffd=sum(ffd), cutless=sum(cutless), validos=sum(f['estado'] == 'valido' for f in principal),
                   favor_cutless=sum(b < a for a, b in zip(ffd, cutless, strict=True)),
                   empates=sum(a == b for a, b in zip(ffd, cutless, strict=True)),
                   favor_ffd=sum(a < b for a, b in zip(ffd, cutless, strict=True)))
    if tuple(balance.values()) != (17726, 17711, 600, 6, 293, 1):
        diferencias.append(dict(campana='principal', campo='balance', **balance))
    json_escribir(destino, dict(base=BASE, balance_principal=balance, diferencias=diferencias,
                                filas=filas))
    if diferencias:
        raise SystemExit(f'{len(diferencias)} discrepancias históricas. Consultar {destino}')
    print(f'{len(filas)} resultados coinciden en métricas, omisiones, tableros y coordenadas. {balance}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('modo', choices=('reproducir', 'catalogo'))
    parser.add_argument('salida', type=Path)
    args = parser.parse_args()
    if args.salida.exists():
        parser.error('La salida ya existe')
    if args.modo == 'reproducir':
        reproducir(args.salida)
    else:
        json_escribir(args.salida, catalogo())
