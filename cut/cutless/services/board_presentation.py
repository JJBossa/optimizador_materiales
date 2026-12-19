"""Datos de presentación derivados; nunca modifica la distribución guardada."""
from collections import Counter
from decimal import Decimal
from math import isfinite

from cutless.packing import reserva_sierra
from cutless.units import convertir_desde_cm, medida_editable, obtener_factor_area_desde_cm2, obtener_simbolo_unidad


TOLERANCIA_CM = 1e-7


def rotulo_retazo(resto, *, escala, minimo, maximo):
    """Ajusta dos líneas con margen para los glifos y devuelve tamaños en cm del plano."""
    ancho_texto = sum(.32 if caracter in ' ,.' else .67 for caracter in resto['medidas_plano'])
    w, h = resto['ancho'], resto['alto']
    horizontal = min(.9*w/ancho_texto, .35*h, maximo/escala)
    vertical = min(.9*h/ancho_texto, .35*w, maximo/escala)
    tamano = max(horizontal, vertical)
    if tamano*escala < minimo:
        return dict(girar=resto['girar_referencia'], referencia=min(resto['texto_referencia'], 1.2*maximo/escala),
                    medidas=0, separacion=0)
    return dict(girar=vertical > horizontal, referencia=1.2*tamano,
                medidas=tamano, separacion=.67*tamano)


def geometria_disponible(vista, margen, cantidad=None):
    """Comprueba que la geometría persistida permite calcular zonas libres."""
    try:
        ancho, alto = float(vista['ancho']), float(vista['alto'])
        if not all(isfinite(v) and v > 0 for v in (ancho, alto)):
            return False
        if not isfinite(margen) or margen < 0:
            return False
        piezas, catalogo = vista['piezas'], vista['catalogo']
        if not isinstance(piezas, list) or not isinstance(catalogo, list):
            return False
        if (cantidad is not None and len(piezas) != cantidad
                or bool(catalogo) != bool(piezas)):
            return False
        tipos = {p['numero']: p for p in catalogo}
        colocadas = Counter(p['numero'] for p in piezas)
        if len(tipos) != len(catalogo) or colocadas.keys() != tipos.keys():
            return False
        for numero, tipo in tipos.items():
            if not all(isinstance(tipo[k], (int, float)) and isfinite(tipo[k]) and tipo[k] > 0
                       for k in ('ancho', 'alto')):
                return False
            if 'cantidad' in tipo and tipo['cantidad'] != colocadas[numero]:
                return False
            if cantidad is not None and ('cantidad' not in tipo or not isinstance(tipo.get('nombre'), str)
                                         or not isinstance(tipo.get('color'), str)):
                return False
        for pieza in piezas:
            x, y, w, h = (float(pieza[k]) for k in ('x', 'y', 'ancho', 'alto'))
            if not all(isfinite(v) for v in (x, y, w, h)):
                return False
            if (min(x, y) < -TOLERANCIA_CM or min(w, h) <= 0
                    or x+w > ancho+TOLERANCIA_CM or y+h > alto+TOLERANCIA_CM):
                return False
            if not isinstance(pieza['nombre'], str) or not isinstance(pieza['color'], str):
                return False
    except (KeyError, TypeError, ValueError, OverflowError):
        return False
    return True


def preparar_plano_horizontal(vista, unidad, margen, *, cantidad=None):
    if not geometria_disponible(vista, margen, cantidad):
        return None
    ancho, alto = float(vista['ancho']), float(vista['alto'])
    girar = alto > ancho
    width, height = (alto, ancho) if girar else (ancho, alto)
    catalogo = {p['numero']: p for p in vista['catalogo']}
    piezas = []
    reservas = []
    for original in vista['piezas']:
        p = dict(original)
        x, y, w, h = (float(p[k]) for k in ('x', 'y', 'ancho', 'alto'))
        ancho_reserva, alto_reserva = reserva_sierra(w, h, x, y, ancho, alto, margen)
        if girar:
            reservas.append((alto-y-alto_reserva, x, alto_reserva, ancho_reserva))
            x, y, w, h = alto-y-h, x, h, w
        else:
            reservas.append((x, y, ancho_reserva, alto_reserva))
        tipo = catalogo[p['numero']]
        medidas = f"{convertir_desde_cm(tipo['ancho'], unidad):g} × {convertir_desde_cm(tipo['alto'], unidad):g} {unidad}"
        p.update(x=x, y=y, ancho=w, alto=h, cx=x+w/2, cy=y+h/2,
                 medida_ancho=convertir_desde_cm(tipo['ancho'], unidad),
                 medida_alto=convertir_desde_cm(tipo['alto'], unidad),
                 texto=min(h/5, w/(max(8, len(p['nombre']), len(medidas))*.65), height*.035))
        # No reducir toda la descripción hasta volverla ilegible. En piezas
        # pequeñas, una referencia mayor enlaza con el detalle de la tabla.
        p['texto_detallado'] = p['texto'] >= width*.008
        p['texto_referencia'] = min(h*.32, w/max(3, len(str(p['numero']))+2), height*.035)
        piezas.append(p)
    # La reserva se calcula antes de girar, en los mismos lados que usa el motor.
    ocupacion = [(max(0., min(width, x)), min(width, max(0., x+w)),
                  max(0., min(height, y)), min(height, max(0., y+h)))
                 for x, y, w, h in reservas]
    cortes = sorted({0., width, *(lado for x1, x2, _, _ in ocupacion for lado in (x1, x2))})
    libres = []
    anteriores = {}
    for left, right in zip(cortes, cortes[1:]):
        ocupados = sorted((y1, y2) for x1, x2, y1, y2 in ocupacion if x1 < right and left < x2)
        cursor = 0.
        gaps = []
        for start, end in ocupados:
            if start > cursor+TOLERANCIA_CM:
                gaps.append((cursor, start))
            cursor = max(cursor, end)
        if cursor < height-TOLERANCIA_CM:
            gaps.append((cursor, height))
        actuales = {}
        for top, bottom in gaps:
            intervalo = (top, bottom)
            rect = anteriores.get(intervalo)
            if rect is None:
                rect = dict(x=left, y=top, ancho=0., alto=bottom-top)
                libres.append(rect)
            rect['ancho'] = right-rect['x']
            actuales[intervalo] = rect
        anteriores = actuales
    pad = height*.14
    vista_ancho = width+pad*1.5
    sobrantes = []
    factor_area = obtener_factor_area_desde_cm2(unidad)
    simbolo_unidad = obtener_simbolo_unidad(unidad)
    for r in sorted(libres, key=lambda rect: (rect['y'], rect['x'])):
        w, h = r['ancho'], r['alto']
        if min(w, h) <= TOLERANCIA_CM:
            continue
        referencia = f'R{len(sobrantes)+1:02d}'
        girar_referencia = h > w * 2
        largo, corto = (h, w) if girar_referencia else (w, h)
        r.update(cx=r['x']+w/2, cy=r['y']+h/2, referencia=referencia,
                 medida_ancho=float(f'{medida_editable(w, unidad):.9g}'),
                 medida_alto=float(f'{medida_editable(h, unidad):.9g}'),
                 superficie=float(f'{w*h*factor_area:.9g}'),
                 girar_referencia=girar_referencia,
                 texto_referencia=min(corto*.65, largo/(len(referencia)*.8), height*.042))
        medidas = [format(Decimal(f'{r[k]:.5g}').normalize(), 'f').replace('.', ',')
                   for k in ('medida_ancho', 'medida_alto')]
        r['medidas_plano'] = f"{' × '.join(medidas)} {simbolo_unidad}"
        sobrantes.append(r)
    area_sobrante = sum(r['ancho'] * r['alto'] for r in sobrantes)
    area_piezas = sum(p['ancho'] * p['alto'] for p in piezas)
    area_reservada_sierra = max(0., width * height - area_sobrante - area_piezas)
    return dict(ancho=width, alto=height, piezas=piezas, sobrantes=sobrantes,
                area_reservada_sierra_cm2=area_reservada_sierra, area_sobrante_cm2=area_sobrante,
                cota_ancho=convertir_desde_cm(width, unidad), cota_alto=convertir_desde_cm(height, unidad),
                centro_x=width/2, centro_y=height/2, pad=pad, cota=-pad*.45,
                origen=-pad, vista_ancho=vista_ancho, vista_alto=height+pad*1.5,
                texto_cota=height*.035)
