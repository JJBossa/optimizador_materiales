"""Etiquetas vectoriales de retazos para imprimir a tamaño real en A4."""
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from matplotlib import get_data_path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


LOGO = Path(__file__).resolve().parents[1] / 'static/cutless/brand-symbol-print.png'
TINTA = HexColor('#1C1008')
MARRON = HexColor('#4E2D01')
BORDE = HexColor('#7D6344')
ANCHO = 91 * mm
ALTO = 42 * mm
ESPACIO = 5 * mm
COLUMNAS = 2
FILAS = 6
FUENTE = 'CutLessSans'
NEGRITA = 'CutLessSans-Bold'
MONO = 'CutLessMono-Bold'


def _dibujar_material(c, material):
    cota = ANCHO - 24
    texto = f'Material: {escape(material)}'
    for tamano in (9, 8, 7):
        bloque = Paragraph(texto, ParagraphStyle('Material', fontName=FUENTE,
                            fontSize=tamano, leading=tamano+1, textColor=TINTA))
        _, altura = bloque.wrap(cota, 20)
        if altura <= 20:
            break
    bloque.drawOn(c, 12, 77-altura)


def generar_etiquetas_retazos(etiquetas, datos):
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    c.setTitle(f"Etiquetas de retazos · {datos['codigo']}")
    c.setAuthor('CutLess')
    fuentes = Path(get_data_path()) / 'fonts/ttf'
    for familia, archivo in [(FUENTE, 'DejaVuSans.ttf'), (NEGRITA, 'DejaVuSans-Bold.ttf'),
                             (MONO, 'DejaVuSansMono-Bold.ttf')]:
        if familia not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(familia, fuentes / archivo))

    for i, (numero, retazo) in enumerate(etiquetas):
        lugar = i % (COLUMNAS * FILAS)
        if i and lugar == 0:
            c.showPage()
        fila, columna = divmod(lugar, COLUMNAS)
        x = (A4[0] - COLUMNAS*ANCHO - ESPACIO) / 2 + columna*(ANCHO+ESPACIO)
        y = A4[1] - 10*mm - ALTO - fila*(ALTO+ESPACIO)
        c.saveState()
        c.translate(x, y)
        c.setStrokeColor(BORDE)
        c.setLineWidth(.55)
        c.rect(0, 0, ANCHO, ALTO)
        c.drawImage(str(LOGO), 12, ALTO-35, 23, 23, mask='auto')
        c.setFillColor(MARRON)
        c.setFont(NEGRITA, 14)
        c.drawString(42, ALTO-27, 'CutLess')
        c.setFont(NEGRITA, 20)
        c.drawRightString(ANCHO-12, ALTO-28, retazo['referencia'])
        c.setFont(FUENTE, 8)
        c.drawRightString(ANCHO-12, ALTO-39, 'Retazo potencialmente reutilizable')

        _dibujar_material(c, datos['material'])
        c.setFillColor(TINTA)
        c.setFont(NEGRITA, 10)
        unidad = datos['unidad']
        c.drawString(12, 44, f"Ancho {retazo['medida_ancho']:.9g} {unidad}  ×  Alto {retazo['medida_alto']:.9g} {unidad}")
        c.setFont(FUENTE, 9)
        espesor = f"{datos['espesor']} mm" if datos['espesor_mm'] is not None else datos['espesor']
        c.drawString(12, 31, f"Espesor: {espesor}")
        c.drawRightString(ANCHO-12, 31, f"Superficie: {retazo['superficie']:.9g} {datos['simbolo_area']}")
        c.setStrokeColor(HexColor('#D9CCB8'))
        c.line(12, 24, ANCHO-12, 24)
        c.setFont(MONO, 8)
        c.drawString(12, 11, retazo['identificador'])
        c.setFont(FUENTE, 8)
        c.drawRightString(ANCHO-12, 11, f'Tablero {numero}')
        c.restoreState()

    c.save()
    buffer.seek(0)
    return buffer
