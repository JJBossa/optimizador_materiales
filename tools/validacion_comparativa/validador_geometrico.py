"""Verificación sobre coordenadas, sin consultar rectángulos libres."""
from collections import Counter
from itertools import combinations
import math

TOL = 1e-5  # cm, escala de la fusión de rectángulos del motor.


def validar(caso, tableros, porcentaje, info):
    solicitadas = Counter({(p['nombre'], p['ancho_cm'], p['alto_cm']): p['cantidad']
                           for p in caso['piezas']})
    colocadas = Counter()
    omitidas = Counter((p['nombre'], p['ancho_cm'], p['alto_cm'])
                       for p in info['piezas_no_colocadas'])
    errores = []
    posiciones = []
    detalle_tableros = []
    ancho, alto = caso['ancho_cm'], caso['alto_cm']
    sierra = caso['sierra_cm']
    area = ancho * alto
    inferior = math.ceil(math.fsum(w*h*c for (_, w, h), c in solicitadas.items()) / area)
    for numero, tablero in enumerate(tableros, 1):
        piezas = tablero['posiciones']
        if not piezas:
            errores.append(f'Tablero vacío {numero}')
        for indice, (x, y, w, h, rot, wo, ho, nombre) in enumerate(piezas, 1):
            colocadas[nombre, wo, ho] += 1
            if not all(map(math.isfinite, (x, y, w, h, wo, ho))):
                errores.append(f'Coordenada o dimensión no finita {numero}/{indice}')
                continue
            if rot and not caso['rotacion']:
                errores.append(f'Rotación no autorizada {numero}/{indice}')
            if (w, h) != ((ho, wo) if rot else (wo, ho)) or min(w, h) <= 0:
                errores.append(f'Dimensiones alteradas {numero}/{indice}')
            if min(x, y) < -TOL or x+w > ancho+TOL or y+h > alto+TOL:
                errores.append(f'Fuera de perímetro {numero}/{indice}')
            posiciones.append(dict(tablero=numero, posicion=indice, nombre=nombre, x_cm=x, y_cm=y,
                                   ancho_original_cm=wo, alto_original_cm=ho, ancho_cm=w, alto_cm=h,
                                   rotada=rot))
        for (i, a), (j, b) in combinations(enumerate(piezas, 1), 2):
            ax, ay, aw, ah = a[:4]
            bx, by, bw, bh = b[:4]
            distancia_x = max(bx-ax-aw, ax-bx-bw)
            distancia_y = max(by-ay-ah, ay-by-bh)
            if max(distancia_x, distancia_y) < sierra-TOL:
                errores.append(f'Superposición o sierra insuficiente {numero}/{i}/{j}')
        usada = math.fsum(p[2]*p[3] for p in piezas if math.isfinite(p[2]*p[3]))
        detalle_tableros.append(dict(tablero=numero, ancho_cm=ancho, alto_cm=alto,
                                     piezas=len(piezas), area_usada_cm2=usada,
                                     area_no_usada_cm2=area-usada, aprovechamiento_pct=100*usada/area))
    if colocadas + omitidas != solicitadas:
        errores.append('Inventario de piezas incorrecto')
    if any((w <= ancho and h <= alto) or (caso['rotacion'] and h <= ancho and w <= alto)
           for _, w, h in omitidas):
        errores.append('Omisión de una pieza individualmente compatible')
    disponible = len(tableros)*area
    usada = math.fsum(t['area_usada_cm2'] for t in detalle_tableros)
    aprovechamiento = 100*usada/disponible if disponible else 0
    if not 0 <= aprovechamiento <= 100 + TOL or abs(porcentaje-aprovechamiento) > .00500001:
        errores.append('Aprovechamiento incoherente')
    if not omitidas and len(tableros) < inferior:
        errores.append('Cantidad de tableros inferior a la cota de superficie')
    esperados = dict(num_tableros=len(tableros), num_piezas_colocadas=colocadas.total(),
                     num_piezas_solicitadas=solicitadas.total(), area_total_disponible=disponible,
                     area_usada_total=usada, desperdicio_total=disponible-usada)
    for clave, valor in esperados.items():
        if not math.isclose(info[clave], valor, rel_tol=1e-12, abs_tol=1e-7):
            errores.append(f'Métrica de motor incoherente {clave}')
    metricas = dict(solicitadas=solicitadas.total(), colocadas=colocadas.total(),
                    omitidas=omitidas.total(), colocadas_pct=100*colocadas.total()/solicitadas.total(),
                    tableros=len(tableros), limite_area=inferior, exceso_sobre_limite=len(tableros)-inferior,
                    area_solicitada_cm2=math.fsum(w*h*c for (_, w, h), c in solicitadas.items()),
                    area_disponible_cm2=disponible, area_usada_cm2=usada,
                    area_no_usada_cm2=disponible-usada, aprovechamiento_pct=aprovechamiento,
                    no_usada_pct=100-aprovechamiento if disponible else None,
                    rotadas=sum(p['rotada'] for p in posiciones), geometria_valida=not errores,
                    completa=not omitidas, errores=errores)
    return metricas, detalle_tableros, posiciones, info['piezas_no_colocadas']
