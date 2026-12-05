"""Gráficos y planos comparativos a escala."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

COLORES = ('#995B12', '#356C49')


def guardar(fig, ruta):
    fig.savefig(ruta.with_suffix('.png'), dpi=220, bbox_inches='tight')
    fig.savefig(ruta.with_suffix('.svg'), bbox_inches='tight')
    plt.close(fig)


def series(directorio, resumen, precios):
    plt.rcParams.update({'figure.facecolor': '#F3EFE6', 'axes.facecolor': '#FFFFFF',
                         'text.color': '#49351D', 'axes.labelcolor': '#49351D',
                         'axes.spines.top': False, 'axes.spines.right': False})
    por_volumen = [r for r in resumen if r['dimension'] == 'solicitadas']
    general = resumen[0]
    for ordinal, titulo, sufijo, unidad in (
        (1, 'Tableros utilizados por volumen', 'tableros', 'Tableros acumulados'),
        (2, 'Aprovechamiento medio por volumen', 'uso_medio', 'Aprovechamiento (%)'),
        (3, 'Superficie sin ocupar por volumen', 'no_usada_m2', 'Área no ocupada (m²)'),
        (4, 'Mediana de tiempos por volumen', 'mediana_ms', 'Tiempo del motor (ms)'),
        (7, 'Casos que alcanzaron la cota de área', 'alcanza_limite', 'Casos comparables (%)'),
    ):
        fig, ax = plt.subplots(figsize=(8, 4.6), layout='constrained')
        ticks = list(range(len(por_volumen)))
        for offset, (alg, color) in enumerate(zip(('FFD', 'CutLess'), COLORES)):
            valores = [r[f'{sufijo}_{alg}'] for r in por_volumen]
            if ordinal == 7:
                valores = [100*v/r['comparables'] if r['comparables'] else 0
                           for v, r in zip(valores, por_volumen)]
            ax.bar([x+(offset-.5)*.36 for x in ticks], valores, width=.36, label=alg, color=color)
        ax.set(xticks=ticks, xticklabels=[r['valor'] for r in por_volumen],
               xlabel='Piezas por conjunto', ylabel=unidad, title=titulo)
        ax.legend(frameon=False)
        ax.grid(axis='y', alpha=.18)
        guardar(fig, directorio / f'{ordinal:02}_{sufijo}')
    fig, ax = plt.subplots(figsize=(7, 4.4), layout='constrained')
    barras = ax.bar(['Menos con CutLess', 'Empates', 'Menos con FFD'],
                    [general['victorias_CutLess'], general['empates'], general['victorias_FFD']],
                    color=[COLORES[1], '#8C8277', COLORES[0]])
    ax.bar_label(barras, padding=4)
    ax.set(ylabel='Casos comparables', title='Resultado por número de tableros')
    ax.margins(y=.14)
    guardar(fig, directorio/'05_balance')
    fig, ax = plt.subplots(figsize=(7, 4.4), layout='constrained')
    for alg, color in zip(('FFD', 'CutLess'), COLORES):
        ax.plot(precios, [general[f'tableros_{alg}']*p/1e6 for p in precios],
                'o-', label=alg, color=color)
    ax.set(xlabel='Precio supuesto por tablero (CLP)', ylabel='Costo acumulado (millones CLP)',
           title='Costo estimado de adquisición')
    ax.set_xticks(precios)
    ax.legend(frameon=False)
    guardar(fig, directorio/'06_costos')


def planos(directorio: Path, par, escala=4):
    c = par['configuracion']
    ancho, alto = c['ancho_cm'], c['alto_cm']
    total = max(len(r['tableros']) for r in par['resultados'].values())
    visibles = min(total, escala)
    fig, axs = plt.subplots(2, visibles, figsize=(3.1*visibles, 8.9),
                            squeeze=False, layout='constrained')
    color = dict(zip([p['nombre'] for p in c['piezas']], plt.get_cmap('tab20').colors))
    for ejes, (alg, r) in zip(axs, par['resultados'].items()):
        for j, ax in enumerate(ejes, 1):
            ax.set_axis_off()
            if j > len(r['tableros']):
                continue
            ax.set(xlim=(0, ancho), ylim=(alto, 0), aspect='equal')
            ax.add_patch(Rectangle((0, 0), ancho, alto, facecolor='#FFFFFF', edgecolor='#49351D'))
            for p in r['posiciones']:
                if p['tablero'] != j:
                    continue
                x, y, w, h = [p[k] for k in ('x_cm', 'y_cm', 'ancho_cm', 'alto_cm')]
                ax.add_patch(Rectangle((x, y), min(ancho-x, w+c['sierra_cm']),
                                       min(alto-y, h+c['sierra_cm']), facecolor='#514638'))
                ax.add_patch(Rectangle((x, y), w, h, facecolor=color[p['nombre']]))
                if w >= 12 and h >= 12:
                    ax.text(x+w/2, y+h/2, p['nombre'], ha='center', va='center', fontsize=7)
            ax.set_title(f'{alg} · tablero {j}/{len(r["tableros"])}', fontsize=10)
    fig.suptitle(f"{c['caso']} · {ancho} × {alto} cm · giro {'sí' if c['rotacion'] else 'no'}\n"
                 f"Piezas por color · reserva oscura de {c['sierra_mm']} mm · espacio libre blanco",
                 fontsize=12)
    guardar(fig, directorio / c['caso'])
