"""Exportación PNG de la geometría horizontal que presenta el visor."""
import io
import textwrap
from math import sqrt

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

from ..espesor import espesor_legible, espesor_valor
from ..services.board_presentation import preparar_plano_horizontal, rotulo_retazo
from ..services.remnants import SIN_GEOMETRIA, SIN_RETAZOS, USO_POTENCIAL, retazos_del_plano
from ..units import convertir_desde_cm


def generar_png_tablero(vista, unidad, margen, numero, total, info, nombre=None, *, retazos):
    plano = preparar_plano_horizontal(vista, unidad, margen)
    listado = retazos_del_plano(plano, numero, retazos)
    codigo = retazos['codigo']
    espesor_mm = retazos['espesor_mm']
    catalogo = vista['catalogo']
    espesor = espesor_valor(espesor_mm)
    nota_espesor = f'Espesor de tablero: {espesor_legible(espesor_mm)}'
    # Altura por contenido: la tabla crece sin reducir la letra del plano.
    nombres = [textwrap.wrap(p['nombre'], 27) for p in catalogo]
    rows = [max(1, len(lineas)) for lineas in nombres]
    table_height = .45 + sum(.34 * lines for lines in rows)
    board_height = 12 * plano['alto'] / plano['ancho'] + .8
    name_lines = textwrap.wrap(nombre or "", 72)
    name_height = .26*len(name_lines) + (.1 if name_lines else 0)
    material = textwrap.wrap(retazos['material'], 36)
    filas_retazos = listado['lista']
    alto_fila = max(.3, .19 * len(material) + .08)
    alto_tabla = .38 + alto_fila*len(filas_retazos) if filas_retazos else 0
    alto_retazos = alto_tabla + (1.25 if filas_retazos else .75)
    height = 1 + board_height + table_height + .7 + name_height + alto_retazos
    dpi = max(1, min(180, int(40_000 / height), int(sqrt(24_000_000 / (14*height)))))
    fig = Figure(figsize=(14, height), dpi=180, facecolor='white')
    FigureCanvasAgg(fig)
    fig.text(.055, 1-.35/height, f'{codigo} · Tablero {numero} de {total}' if codigo else f'Tablero {numero} de {total}',
             fontsize=17, weight='bold', color='#1C1008')
    if name_lines:
        fig.text(.055, 1-.65/height, '\n'.join(name_lines), fontsize=12, va='top')
    fig.text(.055, 1-(.65+name_height)/height,
             f"Aprovechamiento: {info.get('porcentaje_uso', 0):.2f}% · "
             f"Piezas: {info.get('num_piezas', 0)} · "
             f"Desperdicio: {info.get('desperdicio', 0):.2f} cm²", fontsize=11)
    fig.text(.955, 1-(.65+name_height)/height, nota_espesor, ha='right', fontsize=11, weight='bold')
    ax = fig.add_axes([.065, (alto_retazos+table_height+.7)/height, .9, board_height/height])
    ax.set_aspect('equal')
    ax.set_xlim(plano['origen'], plano['ancho']+plano['pad']*.3)
    ax.set_ylim(plano['alto']+plano['pad']*.3, plano['origen'])
    ax.axis('off')
    ax.add_patch(Rectangle((0, 0), plano['ancho'], plano['alto'],
                          facecolor='#F4F3EE', edgecolor='#4E2D01', linewidth=1))
    ax.plot([0, plano['ancho']], [plano['cota']]*2, color='#7D6344', linewidth=.7)
    ax.plot([plano['cota']]*2, [0, plano['alto']], color='#7D6344', linewidth=.7)
    ax.text(plano['centro_x'], plano['cota']-plano['pad']*.18,
            f"{plano['cota_ancho']:g} {unidad}", ha='center', va='bottom', fontsize=11)
    ax.text(plano['cota']-plano['pad']*.18, plano['centro_y'],
            f"{plano['cota_alto']:g} {unidad}", ha='right', va='center', rotation=90, fontsize=11)
    left, right = ax.get_xlim()
    escala = ax.get_position().width * fig.get_figwidth() * 72 / (right-left)
    for resto in plano['sobrantes']:
        patch = Rectangle((resto['x'], resto['y']), resto['ancho'], resto['alto'],
                          facecolor='#E3EFEC', edgecolor='#9AACA8', hatch='///', linewidth=.3)
        ax.add_patch(patch)
        rotulo = rotulo_retazo(resto, escala=escala, minimo=max(7, 720/dpi), maximo=12)
        lineas = [(resto['referencia'], rotulo['referencia'], -rotulo['separacion'], 'bold')]
        if rotulo['medidas']:
            lineas.append((resto['medidas_plano'], rotulo['medidas'], rotulo['separacion'], 'normal'))
        for texto, tamano, desplazamiento, peso in lineas:
            dx, dy = (desplazamiento, 0) if rotulo['girar'] else (0, desplazamiento)
            label = ax.text(resto['cx']+dx, resto['cy']+dy, texto, ha='center', va='center',
                            fontsize=tamano*escala, clip_on=True, weight=peso, color='#164F53',
                            rotation=90 if rotulo['girar'] else 0)
            label.set_clip_path(patch)
    for p in plano['piezas']:
        patch = Rectangle((p['x'], p['y']), p['ancho'], p['alto'],
                          facecolor=p['color'], edgecolor='#263238', linewidth=.8)
        ax.add_patch(patch)
        size = min(11, (p['texto'] if p['texto_detallado'] else p['texto_referencia']) * 12 * 72 / plano['ancho'])
        label = f"P{p['numero']}"
        if p['texto_detallado']:
            label += f"\n{p['nombre']}\n{p['medida_ancho']:g} × {p['medida_alto']:g} {unidad}"
        text = ax.text(p['cx'], p['cy'], label, ha='center', va='center',
                       fontsize=max(4, size), color='#1C1008', clip_on=True)
        text.set_clip_path(patch)
    table_ax = fig.add_axes([.055, (alto_retazos+.3)/height, .9, table_height/height])
    table_ax.axis('off')
    cells = [[str(i), '\n'.join(lineas),
              f"{convertir_desde_cm(p['ancho'], unidad):g} × {convertir_desde_cm(p['alto'], unidad):g}",
              espesor, str(p['cantidad']), f"{p['ancho']*p['alto']*p['cantidad']/10000:.3f}", f"P{p['numero']}"]
             for i, (p, lineas) in enumerate(zip(catalogo, nombres), 1)]
    table = table_ax.table(cellText=cells,
        colLabels=['#', 'Nombre de la pieza', f'Medidas ({unidad})', 'Espesor (mm)', 'Cantidad', 'Área (m²)', 'Referencia'],
        colWidths=[.04, .28, .21, .13, .10, .11, .13], cellLoc='left', bbox=[0, 0, 1, 1])
    table.auto_set_font_size(False); table.set_fontsize(10)
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor('#B7B8AB'); cell.set_linewidth(.4)
        if row == 0:
            cell.set_facecolor('#F4F3EE'); cell.set_text_props(weight='bold')
        else:
            cell.set_height(.34 * rows[row-1]/table_height)
            if col == 6: cell.set_facecolor(catalogo[row-1]['color'])
    table_ax.set_title('Detalle de piezas', loc='left', fontsize=13, weight='bold', pad=12)
    fig.text(.055, (alto_retazos+.02)/height, 'Retazos del tablero', fontsize=13, weight='bold')
    metadatos = SIN_RETAZOS
    if filas_retazos:
        resumen = f"{USO_POTENCIAL}: {len(filas_retazos)} · Superficie total: {listado['superficie']:.9g} {retazos['simbolo_area']}"
        fig.text(.055, (alto_retazos-.23)/height, resumen, fontsize=11)
        fig.text(.055, (alto_retazos-.47)/height, f"Referencia del tablero: {listado['prefijo']}", fontsize=10)
        tabla_retazos = fig.add_axes([.055, .3/height, .9, alto_tabla/height])
        tabla_retazos.axis('off')
        filas = [[r['referencia'], '\n'.join(material), f"{r['medida_ancho']:.9g}", f"{r['medida_alto']:.9g}",
                  retazos['espesor'], f"{r['superficie']:.9g}"] for r in filas_retazos]
        encabezados = ['Ref.', 'Material', f"Ancho ({retazos['unidad']})", f"Alto ({retazos['unidad']})",
                       'Espesor (mm)', f"Superficie ({retazos['simbolo_area']})"]
        tabla = tabla_retazos.table(cellText=filas, colLabels=encabezados,
                    colWidths=[.08, .29, .14, .14, .15, .20], cellLoc='left', bbox=[0, 0, 1, 1])
        tabla.auto_set_font_size(False)
        tabla.set_fontsize(10)
        for (row, _), cell in tabla.get_celld().items():
            cell.set_edgecolor('#A8B9B5')
            cell.set_linewidth(.4)
            if row == 0:
                cell.set_facecolor('#E3EFEC')
                cell.set_text_props(weight='bold')
        metadatos = '\n'.join([resumen, ' | '.join(encabezados), *[
            ' | '.join([r['identificador'], retazos['material'], *fila[2:]])
            for r, fila in zip(filas_retazos, filas)
        ]])
    else:
        fig.text(.055, (alto_retazos-.26)/height, SIN_RETAZOS, fontsize=11)
    buffer = io.BytesIO()
    fig.savefig(buffer, format='png', dpi=dpi,
                metadata={'Description': nota_espesor, 'Retazos': metadatos})
    buffer.seek(0)
    return buffer


def anotar_png_historico(imagen, espesor_mm):
    """Añade una cabecera a la descarga, conservando los píxeles del plano guardado."""
    nota_espesor = f'Espesor de tablero: {espesor_legible(espesor_mm)}'
    altura_cabecera = 72
    fuente = ImageFont.load_default(size=18)
    ancho_texto = max(fuente.getlength(nota_espesor), fuente.getlength(SIN_GEOMETRIA))
    with Image.open(imagen) as original:
        salida = Image.new('RGBA', (max(original.width, int(ancho_texto) + 32), original.height + altura_cabecera), 'white')
        salida.paste(original.convert('RGBA'), (0, altura_cabecera))
    dibujo = ImageDraw.Draw(salida)
    dibujo.text((16, 20), nota_espesor, anchor='lm', fill='#1C1008', font=fuente)
    dibujo.text((16, 48), SIN_GEOMETRIA, anchor='lm', fill='#1C1008', font=fuente)
    metadatos = PngInfo()
    metadatos.add_text('Description', nota_espesor)
    metadatos.add_text('Retazos', SIN_GEOMETRIA)
    buffer = io.BytesIO()
    salida.save(buffer, format='PNG', pnginfo=metadatos)
    buffer.seek(0)
    return buffer
