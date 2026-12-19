import json

from django.contrib import messages
from django.http import FileResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods

from ..models import Optimizacion
from ..exports.remnant_labels import generar_etiquetas_retazos
from ..services import (
    convertir_info_desperdicio_unidad,
    nombre_descarga_excel,
    obtener_resultado_optimizacion,
    preparar_contexto_resultado,
    respuesta_png_tablero,
    respuesta_pdf_optimizacion,
)
from ..utils import (
    generar_excel,
    parsear_piezas_desde_texto,
)
from ..services.board_presentation import preparar_plano_horizontal
from ..services.optimization import info_resultado_guardado
from ..services.remnants import SIN_GEOMETRIA, datos_retazos, retazos_del_plano
from .common import exigir_piezas_completas


@exigir_piezas_completas
def descargar_excel(request, pk):
    """
    Descarga un archivo Excel con la información detallada de la optimización.
    """
    optimizacion = get_object_or_404(Optimizacion, pk=pk, usuario=request.user)
    numero_lista = optimizacion.correlativo

    unidad_opt = getattr(optimizacion, 'unidad_medida', 'cm') or 'cm'
    piezas_parseadas = parsear_piezas_desde_texto(optimizacion.piezas, unidad_opt, estricto=True)
    piezas_con_nombre = [
        {
            'nombre': p['nombre'],
            'ancho': p['ancho'],
            'alto': p['alto'],
            'cantidad': p['cantidad'],
        }
        for p in piezas_parseadas
    ]

    _, _, info_desperdicio = obtener_resultado_optimizacion(
        optimizacion,
        numero_lista=numero_lista,
        generar_imagenes=False,
        solo_guardado=True,
    )

    info_desperdicio_convertida = convertir_info_desperdicio_unidad(
        info_desperdicio, unidad_opt, optimizacion,
    )

    excel_buffer = generar_excel(optimizacion, info_desperdicio_convertida, piezas_con_nombre, numero_lista)

    response = HttpResponse(
        excel_buffer.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{nombre_descarga_excel(numero_lista, optimizacion)}"'
    return response


@require_http_methods(['GET', 'POST'])
def imprimir_etiquetas(request, pk):
    optimizacion = get_object_or_404(Optimizacion, pk=pk, usuario=request.user)
    datos = datos_retazos(optimizacion)
    tableros = []
    disponibles = {}
    for tablero in info_resultado_guardado(optimizacion)['info_tableros']:
        numero = tablero['numero']
        plano = preparar_plano_horizontal(tablero.get('vista_web'), datos['unidad'], optimizacion.margen_corte)
        listado = retazos_del_plano(plano, numero, datos)
        tableros.append({'numero': numero, 'retazos': listado})
        if listado:
            disponibles.update((r['identificador'], (numero, r)) for r in listado['lista'])

    error = ''
    estado = 200
    if request.method == 'POST':
        seleccion = request.POST.getlist('retazos')
        if 'seleccion' in request.POST:
            try:
                seleccion = json.loads(request.POST['seleccion'])
            except ValueError:
                seleccion = []
        if request.POST.get('todos') == '1':
            seleccion = list(disponibles)
        seleccion = (set(seleccion) if isinstance(seleccion, list)
                     and all(isinstance(valor, str) for valor in seleccion) else set())
        if request.POST.get('revision') != datos['revision']:
            error, estado = 'El resultado cambió. Selecciona los retazos de la revisión actual.', 409
        elif not seleccion or not seleccion.issubset(disponibles):
            error, estado = 'Selecciona uno o más retazos de esta optimización.', 400
        else:
            etiquetas = [etiqueta for clave, etiqueta in disponibles.items() if clave in seleccion]
            archivo = generar_etiquetas_retazos(etiquetas, datos)
            respuesta = FileResponse(archivo, as_attachment=True,
                filename=f"{datos['codigo']}-V{datos['revision']}-etiquetas.pdf")
            respuesta['Cache-Control'] = 'private, no-store'
            return respuesta
    respuesta = render(request, 'cutless/imprimir_etiquetas.html', {
        'optimizacion': optimizacion, 'tableros': tableros, 'datos_retazos': datos,
        'sin_geometria_retazos': SIN_GEOMETRIA, 'hay_etiquetas': bool(disponibles), 'error': error,
    }, status=estado)
    respuesta['Cache-Control'] = 'private, no-store'
    return respuesta


@exigir_piezas_completas
def api_tableros_optimizacion(request, pk):
    """
    Imágenes generadas en memoria y presentación web de la geometría guardada.
    """
    from django.http import JsonResponse

    optimizacion = get_object_or_404(Optimizacion, pk=pk, usuario=request.user)

    if request.GET.get('modo') == 'visor':
        from ..services.optimization import contexto_tablero_visor
        from django.template.loader import render_to_string
        try:
            numero = int(request.GET.get('tablero', '1'))
        except (ValueError, TypeError):
            return JsonResponse({'success': False, 'error': 'Número de tablero inválido.'}, status=400)
        if numero < 1:
            return JsonResponse({'success': False, 'error': 'El tablero no existe.'}, status=404)
        try:
            contexto = contexto_tablero_visor(optimizacion, numero)
        except IndexError:
            return JsonResponse({'success': False, 'error': 'El tablero no existe.'}, status=404)
        if contexto is not None:
            item = contexto['tableros_con_imagenes'][0]
            html = render_to_string('cutless/includes/board-layout.html', {**contexto, 'item': item}, request=request)
            response = JsonResponse({'success': True, 'panel': html, 'numero': numero,
                                     'total': contexto['num_tableros'], 'modo': 'geometria'})
            response['Cache-Control'] = 'private, no-store'
            return response
        # Compatibilidad de resultados anteriores sin geometría; conservar su lectura original.
    imagenes_base64, _, info = obtener_resultado_optimizacion(
        optimizacion,
        solo_guardado=True,
    )

    respuesta = {
        'success': True,
        'imagenes': imagenes_base64,
        'total': len(imagenes_base64)
    }
    if request.GET.get('presentacion') == 'horizontal':
        from django.template.loader import render_to_string
        contexto = preparar_contexto_resultado(optimizacion, imagenes_base64, info)
        respuesta['paneles'] = [
            render_to_string('cutless/includes/board-layout.html', {**contexto, 'item': item}, request=request)
            for item in contexto['tableros_con_imagenes']
        ]
    return JsonResponse(respuesta)

@exigir_piezas_completas
def descargar_pdf(request, pk):
    optimizacion = get_object_or_404(Optimizacion, pk=pk, usuario=request.user)
    return respuesta_pdf_optimizacion(optimizacion, numero_lista=optimizacion.correlativo)

@exigir_piezas_completas
def imprimir_plan_corte(request, pk):
    """
    Vista para imprimir el plan de corte de una optimización.
    Renderiza un template optimizado para impresión.
    """
    optimizacion = get_object_or_404(Optimizacion, pk=pk, usuario=request.user)
    
    imagenes, _, info = obtener_resultado_optimizacion(optimizacion, generar_imagenes=False, solo_guardado=True)
    contexto = preparar_contexto_resultado(optimizacion, imagenes, info)
    contexto['numero_lista'] = optimizacion.correlativo
    return render(request, 'cutless/imprimir_plan_corte.html', contexto)


@exigir_piezas_completas
def descargar_png(request, pk, tablero_num=None):
    """
    Descarga una imagen PNG de un tablero específico de una optimización.
    Si tablero_num no se especifica, descarga la primera imagen (tablero 1).
    """
    optimizacion = get_object_or_404(Optimizacion, pk=pk, usuario=request.user)
    if tablero_num is None:
        tablero_num = 1

    respuesta = respuesta_png_tablero(optimizacion, tablero_num, numero_lista=optimizacion.correlativo)
    if respuesta is None:
        messages.error(request, f"El tablero #{tablero_num} no existe.")
        return redirect('cutless:historial')
    return respuesta

