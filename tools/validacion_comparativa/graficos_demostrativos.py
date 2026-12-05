"""Planos a escala y gráficos de sensibilidad de la etapa 2."""
from PIL import Image
from graficos import plt, Rectangle, guardar, COLORES

CREMA = '#F3EFE6'
MARRON = '#49351D'
PIEZAS = dict(A='#E6AB58', B='#83B99A', C='#D9918A', D='#A6B4D1', E='#DDC48A')


def tablero(ax, posiciones, titulo, candidato=None):
    ax.set(xlim=(0, 122), ylim=(244, 0), aspect='equal', title=titulo)
    ax.set_axis_off()
    ax.add_patch(Rectangle((0, 0), 122, 244, facecolor='white', edgecolor=MARRON))
    for ident, (x, y, w, h, _, _, _, tipo) in posiciones:
        ax.add_patch(Rectangle((x, y), w, h, facecolor=PIEZAS[tipo], edgecolor=MARRON, lw=.65))
        ax.text(x+w/2, y+h/2, ident, ha='center', va='center', color=MARRON)
    if candidato:
        x, y, etiqueta = candidato
        ax.add_patch(Rectangle((x, y), 30, 140, facecolor='none', edgecolor='#AC452E', ls='--', lw=2))
        ax.text(x+15, y+70, etiqueta, ha='center', va='center', color='#8F3522')


def plano(trazas, paso, ruta, clave):
    fig = plt.figure(figsize=(13, 5.7), layout='constrained')
    grupos = fig.subfigures(1, 2, width_ratios=(3, 2))
    for grupo, (alg, pasos), cantidad in zip(grupos, trazas.items(), (3, 2)):
        estado = pasos[paso-1]['despues']
        total = sum(t['ocupada_cm2'] for t in estado)
        grupo.suptitle(f'{alg} · {len(estado)} tableros · {total/(len(estado)*29768):.2%} de uso'.replace('.', ','),
                       fontsize=13)
        for i, ax in enumerate(grupo.subplots(1, cantidad, squeeze=False)[0], 1):
            if i > len(estado):
                ax.set_axis_off()
                continue
            p = [(p['id'], p['posicion']) for p in pasos[:paso] if p['tablero'] == i]
            uso = estado[i-1]['ocupada_cm2']/29768
            tablero(ax, p, f'Tablero {i} · {uso:.1%}'.replace('.', ','))
    ahorro = len(trazas['FFD'][paso-1]['despues'])-len(trazas['CutLess'][paso-1]['despues'])
    fig.suptitle(f'{clave} · paso {paso}/9 · {trazas["FFD"][paso-1]["id"]} · OSB 122 × 244 cm · sierra 3 mm\n'
                 f'FFD − CutLess: {ahorro:+d} tableros', fontsize=15)
    guardar(fig, ruta)


def decision(trazas, ruta):
    fig, ejes = plt.subplots(1, 2, figsize=(7.4, 6), layout='constrained')
    pasos = trazas['CutLess']
    c = pasos[4]
    for i, (ax, ganador) in enumerate(zip(ejes, ('FFD', 'CutLess')), 1):
        consulta = next(d for d in c['consultas'] if d['tablero'] == i)
        tablero(ax, [(p['id'], p['posicion']) for p in pasos[:4] if p['tablero'] == i],
                f"Tablero {i} · elegido por {ganador}\n{consulta['ocupada_cm2']:,} cm² antes\n"
                f"{consulta['restante_cm2']:,} cm² restantes con C1".replace(',', '.'),
                (*consulta['ancla'][:2], 'C1'))
    fig.suptitle('CD-01-R0 · dos anclas compatibles para C1\n'
                 'FFD ocupa el hueco junto a D1. CutLess lo conserva para E1 y E2.')
    guardar(fig, ruta)


def graficos(salida, trazas, comparaciones):
    plt.rcParams.update({'figure.facecolor': CREMA, 'axes.facecolor': '#FFFFFF',
                         'text.color': MARRON, 'axes.labelcolor': MARRON,
                         'axes.spines.top': False, 'axes.spines.right': False})
    e = salida/'evidencias'
    g = salida/'graficos'
    for clave, t in trazas.items():
        plano(t, 9, e/(clave+'_final'), clave)
    t = trazas['CD-01-R0']
    decision(t, e/'CD-01-R0_decision_C1')
    sec = e/'secuencia_CD-01-R0'
    sec.mkdir(exist_ok=True)
    fotogramas = []
    for paso in range(1, 10):
        ruta = sec/f'paso_{paso:02d}'
        plano(t, paso, ruta, 'CD-01-R0')
        with Image.open(ruta.with_suffix('.png')) as png:
            png.thumbnail((1250, 650))
            fotogramas.append(png.convert('RGB'))
    fotogramas[0].save(e/'CD-01-R0_secuencia.gif', save_all=True,
                      append_images=fotogramas[1:], loop=0, duration=[1050]*8+[2000])
    base = next(c for c in comparaciones if c['caso'] == 'CD-01-R0')
    for campo, titulo, unidad, factor in [
        ('tableros', 'Tableros utilizados', 'Tableros', 1),
        ('aprovechamiento_pct', 'Aprovechamiento global', '%', 1),
        ('area_no_usada_cm2', 'Superficie no utilizada', 'cm²', 1),
        ('tableros', 'Compra ilustrativa a 25.000 CLP por tablero', 'CLP', 25000),
    ]:
        fig, ax = plt.subplots(figsize=(6, 3.6), layout='constrained')
        barras = ax.bar(['FFD', 'CutLess'], [base[f'{campo}_{alg}']*factor for alg in ('FFD', 'CutLess')],
                        color=COLORES)
        ax.bar_label(barras, fmt='%.2f' if unidad == '%' else '%.0f', padding=4)
        ax.set(title='CD-01-R0 · '+titulo, ylabel=unidad)
        ax.margins(y=.15)
        guardar(fig, g/('costo_CLP' if factor > 1 else campo))
    fig, ax = plt.subplots(figsize=(7, 4), layout='constrained')
    for rot, marca, linea in [(False, 'o', '-'), (True, 'x', '--')]:
        filas = [c for c in comparaciones if c['grupo'] == 'sierra' and c['rotacion'] == rot]
        ax.plot([c['sierra_mm'] for c in filas], [c['ahorro_tableros'] for c in filas],
                marker=marca, linestyle=linea, label='Con giro' if rot else 'Sin giro')
    ax.set(xlabel='Sierra (mm)', ylabel='Tableros FFD − CutLess', title='Sensibilidad al ancho de sierra',
           yticks=[0, 1, 2], ylim=(-.2, 2.2))
    ax.legend(frameon=False)
    guardar(fig, g/'sensibilidad_sierra')
    fig, ax = plt.subplots(figsize=(7, 4), layout='constrained')
    for i, rot in enumerate((False, True)):
        filas = [c for c in comparaciones if c['grupo'] == 'dimensional' and c['rotacion'] == rot]
        ax.bar([i-.16, i+.16], [sum(r['ganador']==a for r in filas) for a in ('CutLess', 'empate')],
               width=.3, color=(COLORES[1], '#A7A09A'))
    ax.set(xticks=[0, 1], xticklabels=['Sin giro', 'Con giro'], ylabel='Variantes de 40',
           title='Sensibilidad dimensional · verde: CutLess · gris: empate')
    guardar(fig, g/'sensibilidad_dimensional')
    fig, ax = plt.subplots(figsize=(6, 4), layout='constrained')
    for i, (alg, color) in enumerate(zip(('FFD', 'CutLess'), COLORES)):
        valores = [c[f'tableros_{alg}'] for c in comparaciones if c['caso'] in ('CD-01-R0', 'CD-01-R1')]
        ax.bar([x+(i-.5)*.34 for x in (0, 1)], valores, width=.34, color=color, label=alg)
    ax.set(xticks=[0, 1], xticklabels=['CD-01-R0', 'CD-01-R1'], ylabel='Tableros', title='Influencia del giro')
    ax.legend(frameon=False)
    guardar(fig, g/'influencia_rotacion')
