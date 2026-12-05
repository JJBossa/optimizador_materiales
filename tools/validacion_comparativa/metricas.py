"""Comparaciones emparejadas y resúmenes reutilizados por todas las salidas."""
from statistics import mean, median

PRECIOS = (15000, 25000, 35000)
ALGORITMOS = ('FFD', 'CutLess')


def comparar(par):
    base = {k: v for k, v in par['configuracion'].items() if k != 'piezas'}
    a, b = [par['resultados'][motor] for motor in ALGORITMOS]
    fila = dict(base, estado_FFD=a['estado'], estado_CutLess=b['estado'])
    for motor, run in zip(ALGORITMOS, (a, b)):
        for clave in ('tableros', 'limite_area', 'aprovechamiento_pct', 'area_no_usada_cm2'):
            fila[f'{clave}_{motor}'] = (run['metricas'] or {}).get(clave)
        fila[f'mediana_ms_{motor}'] = (run['tiempos']['mediana_ns']/1e6
                                      if run['tiempos']['mediana_ns'] is not None else None)
    if a['estado'] != 'valido' or b['estado'] != 'valido':
        return dict(fila, ganador='excluido', ahorro_tableros=None, ahorro_pct=None)
    ffd, cut = fila['tableros_FFD'], fila['tableros_CutLess']
    ahorro = ffd-cut
    return dict(fila, ganador='CutLess' if ahorro > 0 else 'FFD' if ahorro < 0 else 'empate',
                ahorro_tableros=ahorro, ahorro_pct=100*ahorro/ffd)


def resumir(filas, dimension, valor):
    validas = [p for p in filas if p['ganador'] != 'excluido']
    resumen = dict(dimension=dimension, valor=valor, casos=len(filas), comparables=len(validas),
                   excluidos=len(filas)-len(validas),
                   victorias_CutLess=sum(p['ganador'] == 'CutLess' for p in validas),
                   empates=sum(p['ganador'] == 'empate' for p in validas),
                   victorias_FFD=sum(p['ganador'] == 'FFD' for p in validas))
    for alg in ALGORITMOS:
        usos = [p[f'aprovechamiento_pct_{alg}'] for p in validas]
        resumen.update({
            f'tableros_{alg}': sum(p[f'tableros_{alg}'] for p in validas),
            f'no_usada_m2_{alg}': sum(p[f'area_no_usada_cm2_{alg}'] for p in validas)/10000,
            f'uso_medio_{alg}': mean(usos) if usos else None,
            f'uso_mediano_{alg}': median(usos) if usos else None,
            f'mediana_ms_{alg}': median(p[f'mediana_ms_{alg}'] for p in validas) if usos else None,
            f'alcanza_limite_{alg}': sum(p[f'tableros_{alg}'] == p[f'limite_area_{alg}'] for p in validas),
        })
    ffd, cut = (resumen[f'tableros_{alg}'] for alg in ALGORITMOS)
    return dict(resumen, ahorro_tableros=ffd-cut, ahorro_pct=(100*(ffd-cut)/ffd if ffd else None))


def agrupar(filas):
    principales = [p for p in filas if p['grupo'] == 'principal']
    yield resumir(principales, 'general', 'todos')
    for clave in ('solicitadas', 'familia', 'rotacion'):
        for valor in sorted({p[clave] for p in principales}):
            yield resumir([p for p in principales if p[clave] == valor], clave, valor)


def economia(filas, precios):
    for fila in filas:
        if fila['ganador'] == 'excluido':
            continue
        for orden, precio in enumerate(precios, 1):
            ffd, cut = (fila[f'tableros_{alg}'] for alg in ALGORITMOS)
            yield dict(caso=fila['caso'], grupo=fila['grupo'], escenario_precio=orden,
                       precio_CLP=precio, tableros_FFD=ffd, tableros_CutLess=cut,
                       costo_FFD_CLP=ffd*precio, costo_CutLess_CLP=cut*precio,
                       ahorro_CLP=(ffd-cut)*precio, ahorro_pct=fila['ahorro_pct'])
