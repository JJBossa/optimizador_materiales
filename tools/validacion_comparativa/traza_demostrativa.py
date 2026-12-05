"""Observa los marcos de ambos motores, sin sustituir sus decisiones."""
from collections import Counter
import inspect
import sys

from ejecutar_validacion import optimizar_corte
from cutless.packing import EPS, reserva_sierra


def argumentos(caso):
    return ([(p['ancho_cm'], p['alto_cm'], p['cantidad']) for p in caso['piezas']],
            caso['ancho_cm'], caso['alto_cm'], caso['rotacion'], caso['sierra_cm'],
            [p['nombre'] for p in caso['piezas']])


def estado(tableros):
    return [dict(tablero=i, ocupada_cm2=sum(p[2]*p[3] for p in t['posiciones']),
                 libres=list(t['free_rects']), posiciones=list(t['posiciones']))
            for i, t in enumerate(tableros, 1)]


def trazar(caso, algoritmo, motor, referencia):
    """Registra llamadas reales al selector de anclas y las colocaciones observadas."""
    pasos = []
    ids = Counter()
    fuente = inspect.getsource(optimizar_corte).splitlines()
    linea_clave = next(i for i, s in enumerate(fuente) if 'if best_key is None' in s)
    linea_clave += motor.__code__.co_firstlineno
    ancho, alto = caso['ancho_cm'], caso['alto_cm']
    sierra = caso['sierra_cm']
    anterior = None
    consulta = None

    def observar(frame, evento, valor):
        nonlocal anterior, consulta
        padre = frame.f_back
        nombre = frame.f_code.co_name
        if not padre or padre.f_code is not motor.__code__:
            return None
        if nombre == '_mejor_ancla':
            if evento == 'call':
                interno = padre.f_locals
                pieza = interno['pieza']
                if pieza is not anterior:
                    anterior = pieza
                    ids[pieza['nombre']] += 1
                    pasos.append(dict(paso=len(pasos)+1, id=f"{pieza['nombre']}{ids[pieza['nombre']]}",
                                      pieza=dict(pieza), antes=estado(interno['tableros']),
                                      orientaciones=interno['orientaciones'], consultas=[]))
                actual = frame.f_locals
                tablero = next((i for i, t in enumerate(interno['tableros'], 1)
                                if t is actual['tablero']), len(interno['tableros'])+1)
                ocupada = (pasos[-1]['antes'][tablero-1]['ocupada_cm2']
                           if tablero <= len(pasos[-1]['antes']) else 0)
                rotada = interno['rot']
                restante = ancho*alto-ocupada-pieza['area']
                puntuacion = ([restante, int(rotada), tablero-1
                              if tablero <= len(pasos[-1]['antes']) else tablero]
                              if algoritmo == 'CutLess' else [tablero, int(rotada)])
                consulta = dict(tablero=tablero, rotada=rotada, ocupada_cm2=ocupada,
                                dimensiones_cm=[actual['wg'], actual['hg']],
                                restante_cm2=restante, compatibles=[], puntuacion=puntuacion)
                pasos[-1]['consultas'].append(consulta)
            elif evento == 'line' and frame.f_lineno == linea_clave:
                actual = frame.f_locals
                consulta['compatibles'].append(dict(
                    libre=[actual[k] for k in ('fx', 'fy', 'fw', 'fh')],
                    reserva=[actual[k] for k in ('bw', 'bh')], clave=actual['key']))
            elif evento == 'return':
                consulta['ancla'] = valor
            return observar
        if nombre == '_aplicar_pieza' and evento == 'return':
            interno = padre.f_locals
            paso = pasos[-1]
            indice = interno['indice']
            despues = estado(interno['tableros'])
            paso.update(tablero=indice+1, apertura=indice >= len(paso['antes']),
                        posicion=despues[indice]['posiciones'][-1], despues=despues,
                        motivo=('mínima clave área restante, giro y antigüedad' if algoritmo == 'CutLess'
                                else 'primer tablero compatible, orientación original primero'))
        return observar if nombre == '_aplicar_pieza' else None

    previo = sys.gettrace()
    sys.settrace(observar)
    try:
        obtenido = motor(*argumentos(caso))
    finally:
        sys.settrace(previo)
    if obtenido != referencia:
        raise ValueError('La ejecución observada difiere del motor sin instrumentación')
    if len(pasos) != caso['solicitadas'] or any('posicion' not in p for p in pasos):
        raise ValueError('Traza incompleta')
    # Reconstrucción contrafactual solo para orientaciones/tableros que el motor omitió.
    for paso in pasos:
        consultados = {(c['tablero'], c['rotada']) for c in paso['consultas']}
        extra = []
        for tablero in paso['antes']:
            for w, h, rot in paso['orientaciones']:
                if (tablero['tablero'], rot) in consultados:
                    continue
                compatibles = []
                for x, y, rw, rh in tablero['libres']:
                    bw, bh = reserva_sierra(w, h, x, y, ancho, alto, sierra)
                    if x+w <= ancho+EPS and y+h <= alto+EPS and bw <= rw+EPS and bh <= rh+EPS:
                        compatibles.append(dict(x=x, y=y, clave=[rw-bw, rh-bh, y, x]))
                extra.append(dict(tablero=tablero['tablero'], rotada=rot, compatibles=compatibles,
                                  restante_cm2=ancho*alto-tablero['ocupada_cm2']-paso['pieza']['area']))
        paso['contrafactuales_no_evaluados'] = extra
    return pasos
