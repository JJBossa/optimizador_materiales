"""Plano vectorial horizontal compartido con la presentación web, sin recalcular cortes."""
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit

from cutless.espesor import espesor_legible, espesor_valor
from cutless.services.board_presentation import preparar_plano_horizontal, rotulo_retazo
from cutless.services.remnants import SIN_RETAZOS, USO_POTENCIAL, retazos_del_plano
from cutless.units import convertir_desde_cm


def dibujar_tablero(c, vista, unidad, margen, numero, total, width, height, info, nombre, *, datos):
    plano = preparar_plano_horizontal(vista, unidad, margen)
    codigo = datos['codigo']
    espesor_mm = datos['espesor_mm']
    c.setFillColor(HexColor('#1C1008'))
    c.setFont('Helvetica-Bold', 16)
    c.drawString(40, height - 45, f'{codigo} · Tablero {numero} de {total}' if codigo else f'Tablero {numero} de {total}')
    extra = 20 if nombre else 0
    if nombre:
        texto = nombre
        c.setFont('Helvetica', 11)
        while c.stringWidth(texto, 'Helvetica', 11) > width-80:
            texto = texto[:-2] + '…'
        c.drawString(40, height-65, texto)
    if info:
        c.setFont('Helvetica', 10)
        c.drawString(40, height-65-extra, f"Aprovechamiento: {info.get('porcentaje_uso', 0):.2f}% · Piezas: {info.get('num_piezas', 0)} · Desperdicio: {info.get('desperdicio', 0):.2f} cm²")
    c.setFont('Helvetica-Bold', 10)
    c.drawRightString(width-40, height-65-extra, f'Espesor de tablero: {espesor_legible(espesor_mm)}')
    scale = min((width - 100) / plano['ancho'], (height * .44) / plano['alto'])
    left = (width - plano['ancho'] * scale) / 2
    top = height - 100 - extra
    bottom = top - plano['alto'] * scale
    def rect(p, fill):
        c.setFillColor(HexColor(fill))
        c.setStrokeColor(HexColor('#263238'))
        c.setLineWidth(.6)
        c.rect(left+p['x']*scale, top-(p['y']+p['alto'])*scale,
               p['ancho']*scale, p['alto']*scale, fill=1, stroke=1)
    rect(dict(x=0, y=0, ancho=plano['ancho'], alto=plano['alto']), '#F4F3EE')
    c.setFillColor(HexColor('#1C1008'))
    c.setFont('Helvetica', 11)
    c.drawCentredString(width/2, top+18, f"{plano['cota_ancho']:g} {unidad}")
    c.saveState()
    c.translate(left-20, (top+bottom)/2)
    c.rotate(90)
    c.drawCentredString(0, 0, f"{plano['cota_alto']:g} {unidad}")
    c.restoreState()
    c.setStrokeColor(HexColor('#7D6344'))
    c.line(left, top+10, left+plano['ancho']*scale, top+10)
    c.line(left-10, bottom, left-10, top)
    for resto in plano['sobrantes']:
        x = left+resto['x']*scale
        y = top-(resto['y']+resto['alto'])*scale
        w, h = resto['ancho']*scale, resto['alto']*scale
        c.saveState()
        path = c.beginPath()
        path.rect(x, y, w, h)
        c.setFillColor(HexColor('#E3EFEC'))
        c.setStrokeColor(HexColor('#72938D'))
        c.setLineWidth(.45)
        c.drawPath(path, fill=1, stroke=1)
        c.clipPath(path, stroke=0)
        c.setStrokeColor(HexColor('#B7B8AB'))
        c.setLineWidth(.4)
        for offset in range(-int(h), int(w)+8, 7):
            c.line(x+offset, y, x+offset+h, y+h)
        rotulo = rotulo_retazo(resto, escala=scale, minimo=7, maximo=10)
        tamano = rotulo['referencia'] * scale
        separacion = rotulo['separacion'] * scale
        c.translate(x+w/2, y+h/2)
        if rotulo['girar']:
            c.rotate(90)
        c.setFillColor(HexColor('#164F53'))
        c.setFont('Helvetica-Bold', tamano)
        c.drawCentredString(0, separacion-tamano*.32, resto['referencia'])
        if rotulo['medidas']:
            tamano = rotulo['medidas'] * scale
            c.setFont('Helvetica', tamano)
            c.drawCentredString(0, -separacion-tamano*.32, resto['medidas_plano'])
        c.restoreState()
    for pieza in plano['piezas']:
        rect(pieza, pieza['color'])
        x, y = left+pieza['cx']*scale, top-pieza['cy']*scale
        detallado = pieza['texto_detallado']
        size = min(11, (pieza['texto'] if detallado else pieza['texto_referencia'])*scale)
        c.setFillColor(HexColor('#1C1008'))
        # En piezas muy pequeñas, la referencia conserva la relación con la tabla.
        c.setFont('Helvetica-Bold', max(4, size))
        c.drawCentredString(x, y+(size if detallado else -size*.3), f"P{pieza['numero']}")
        if detallado:
            c.setFont('Helvetica', size)
            c.drawCentredString(x, y-size*.25, pieza['nombre'])
            c.drawCentredString(x, y-size*1.5, f"{pieza['medida_ancho']:g} × {pieza['medida_alto']:g} {unidad}")
    y = bottom-35
    c.setFont('Helvetica-Bold', 12)
    c.drawString(40, y, 'Detalle de piezas')
    y -= 24
    columns = [40, 78, 237, 345, 440, 509]
    headers = ['Ref.', 'Nombre', f'Medidas ({unidad})', 'Espesor (mm)', 'Cantidad', 'Área (m²)']
    espesor = espesor_valor(espesor_mm)
    def encabezado(y):
        c.setFillColor(HexColor('#1C1008')); c.setFont('Helvetica-Bold', 10)
        for x, text in zip(columns, headers): c.drawString(x, y, text)
    encabezado(y)
    for pieza in vista['catalogo']:
        y -= 25
        if y < 60:
            c.showPage(); y = height-55
            encabezado(y); y -= 25
        c.setFillColor(HexColor(pieza['color'])); c.rect(40, y-2, 9, 9, fill=1, stroke=0)
        c.setFillColor(HexColor('#1C1008')); c.setFont('Helvetica', 10)
        values = [f"P{pieza['numero']}", pieza['nombre'],
                  f"{convertir_desde_cm(pieza['ancho'], unidad):g} × {convertir_desde_cm(pieza['alto'], unidad):g}",
                  espesor, str(pieza['cantidad']), f"{pieza['ancho']*pieza['alto']*pieza['cantidad']/10000:.3f}"]
        for x, text, limit in zip(columns, values, [25, 148, 102, 89, 63, 63]):
            while c.stringWidth(text, 'Helvetica', 10) > limit and len(text) > 1:
                text = text[:-2] + '…'
            c.drawString(x+(12 if x == 40 else 0), y, text)
    _dibujar_tabla_retazos(c, retazos_del_plano(plano, numero, datos), datos, y-32, height)


def _dibujar_tabla_retazos(c, listado, datos, y, height):
    columnas = [40, 86, 253, 329, 405, 493]
    encabezados = ['Ref.', 'Material', f"Ancho ({datos['unidad']})", f"Alto ({datos['unidad']})",
                   'Espesor (mm)', f"Superficie ({datos['simbolo_area']})"]
    lista = listado['lista']

    def encabezado(y):
        c.setFillColor(HexColor('#1C1008'))
        c.setFont('Helvetica-Bold', 12)
        c.drawString(40, y, 'Retazos del tablero')
        c.setFont('Helvetica', 9)
        if not lista:
            c.drawString(40, y-16, SIN_RETAZOS)
        else:
            c.drawString(40, y-16, f"{USO_POTENCIAL}: {len(lista)} · Superficie total: {listado['superficie']:.9g} {datos['simbolo_area']}")
            c.drawString(40, y-31, f"Referencia del tablero: {listado['prefijo']}")
            c.setFont('Helvetica-Bold', 9)
            for x, texto in zip(columnas, encabezados):
                c.drawString(x, y-51, texto)
        return y-68

    if y < 128:
        c.showPage()
        y = height-55
    y = encabezado(y)
    material = simpleSplit(datos['material'], 'Helvetica', 9, 154)
    for resto in lista:
        altura_fila = max(20, 11*len(material)+8)
        if y-altura_fila < 45:
            c.showPage()
            y = encabezado(height-55)
        c.setFont('Helvetica', 9)
        c.drawString(columnas[0], y, resto['referencia'])
        for linea, texto in enumerate(material):
            c.drawString(columnas[1], y-11*linea, texto)
        medidas = [f"{resto['medida_ancho']:.9g}", f"{resto['medida_alto']:.9g}",
                   datos['espesor'], f"{resto['superficie']:.9g}"]
        for x, texto in zip(columnas[2:], medidas):
            c.drawString(x, y, texto)
        y -= altura_fila
