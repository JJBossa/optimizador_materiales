from django.contrib import messages
from django.forms import formset_factory
from django.http import HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404

from ..forms import PlantillaForm, TableroForm, PiezaForm
from ..models import Plantilla, Optimizacion
from ..pieces import piezas_como_csv
from ..units import margen_en_mm, medida_editable
from .common import _materiales_data_index, exigir_piezas_completas, leer_id_optimizacion


def editar_plantilla(request, pk):
    """
    Edita una plantilla existente.
    """
    plantilla = get_object_or_404(Plantilla, pk=pk)
    
    # Verificar permisos: solo puede editar si es suya o es predefinida
    if not plantilla.es_predefinida and plantilla.usuario != request.user:
        messages.error(request, "No tienes permiso para editar esta plantilla.")
        return redirect('cutless:lista_plantillas')
    
    copiar_sistema = plantilla.es_predefinida
    form = PlantillaForm(
        request.POST if request.method == 'POST' else None,
        instance=plantilla, user=request.user, conservar_nombre=not copiar_sistema,
    )
    if request.method == "POST":
        if form.is_valid():
            plantilla_actualizada = form.save(commit=False)
            if copiar_sistema:
                plantilla_actualizada.pk = None
                plantilla_actualizada.es_predefinida = False
                plantilla_actualizada.usuario = request.user
            plantilla_actualizada.save()
            accion = 'copiada a tus plantillas' if copiar_sistema else 'actualizada'
            messages.success(request, f'Plantilla "{plantilla_actualizada.nombre}" {accion}.')
            return redirect('cutless:lista_plantillas')
    
    return render(request, 'cutless/editar_plantilla.html', {
        'form': form,
        'plantilla': plantilla,
    })

@exigir_piezas_completas
def crear_plantilla(request):
    """
    Crea una nueva plantilla desde una optimización o desde cero.
    """
    # Si viene desde una optimización específica
    referencia = request.GET.get('optimizacion')
    optimizacion = None
    if referencia:
        optimizacion_id = leer_id_optimizacion(referencia)
        if optimizacion_id is None:
            return HttpResponseBadRequest('La optimización seleccionada tiene un identificador inválido.',
                                          content_type='text/plain; charset=utf-8')
        optimizacion = get_object_or_404(Optimizacion, pk=optimizacion_id, usuario=request.user)
    
    if request.method == "POST":
        form = PlantillaForm(request.POST, user=request.user, origen_tablero=optimizacion)
        if form.is_valid():
            plantilla = form.save(commit=False)
            plantilla.usuario = request.user
            plantilla.es_predefinida = False
            plantilla.save()
            messages.success(request, f'✅ Plantilla "{plantilla.nombre}" creada exitosamente.')
            return redirect('cutless:lista_plantillas')
    else:
        form = PlantillaForm(user=request.user)
        if optimizacion:
            # Prellenar datos desde la optimización
            unidad_opt = getattr(optimizacion, 'unidad_medida', 'cm') or 'cm'
            ancho_mostrar = medida_editable(optimizacion.ancho_tablero, unidad_opt)
            alto_mostrar = medida_editable(optimizacion.alto_tablero, unidad_opt)
            margen_mm = margen_en_mm(optimizacion.margen_corte)
            
            form.initial['nombre'] = f"Plantilla de {optimizacion.fecha.strftime('%d/%m/%Y')}"
            form.initial['ancho_tablero'] = ancho_mostrar
            form.initial['alto_tablero'] = alto_mostrar
            form.initial['espesor_mm'] = optimizacion.espesor_mm
            form.initial['unidad_medida'] = unidad_opt
            form.initial['piezas'] = piezas_como_csv(optimizacion.piezas)
            form.initial['permitir_rotacion'] = optimizacion.permitir_rotacion
            form.initial['margen_corte'] = margen_mm
    
    return render(request, 'cutless/crear_plantilla.html', {
        'form': form,
        'optimizacion': optimizacion,
    })

def lista_plantillas(request):
    """
    Lista todas las plantillas del usuario y las predefinidas del sistema.
    """
    # Plantillas del usuario
    plantillas_usuario = Plantilla.objects.filter(usuario=request.user, es_predefinida=False)
    
    # Plantillas predefinidas del sistema
    plantillas_sistema = Plantilla.objects.filter(es_predefinida=True)
    
    # Búsqueda
    busqueda = request.GET.get('busqueda', '').strip()
    categoria_filtro = request.GET.get('categoria', '')
    
    if busqueda:
        plantillas_usuario = plantillas_usuario.filter(nombre__icontains=busqueda)
        plantillas_sistema = plantillas_sistema.filter(nombre__icontains=busqueda)
    
    if categoria_filtro:
        plantillas_usuario = plantillas_usuario.filter(categoria=categoria_filtro)
        plantillas_sistema = plantillas_sistema.filter(categoria=categoria_filtro)
    
    return render(request, 'cutless/lista_plantillas.html', {
        'plantillas_usuario': plantillas_usuario,
        'plantillas_sistema': plantillas_sistema,
        'busqueda': busqueda,
        'categoria_filtro': categoria_filtro,
    })

def eliminar_plantilla(request, pk):
    """
    Elimina una plantilla.
    """
    plantilla = get_object_or_404(Plantilla, pk=pk, usuario=request.user, es_predefinida=False)
    
    if request.method == "POST":
        nombre = plantilla.nombre
        plantilla.delete()
        messages.success(request, f'✅ Plantilla "{nombre}" eliminada exitosamente.')
        return redirect('cutless:lista_plantillas')
    
    return render(request, 'cutless/eliminar_plantilla.html', {
        'plantilla': plantilla,
    })

@exigir_piezas_completas
def usar_plantilla(request, pk):
    """
    Carga una plantilla en el formulario de optimización.
    """
    plantilla = get_object_or_404(Plantilla, pk=pk)
    
    # Verificar permisos: solo puede usar si es suya o es predefinida
    if not plantilla.es_predefinida and plantilla.usuario != request.user:
        messages.error(request, "No tienes permiso para usar esta plantilla.")
        return redirect('cutless:lista_plantillas')
    
    # Las plantillas antiguas también deben cumplir las reglas actuales antes de cargarse.
    validacion = PlantillaForm({
        'nombre': plantilla.nombre, 'descripcion': plantilla.descripcion,
        'categoria': plantilla.categoria, 'unidad_medida': plantilla.unidad_medida,
        'ancho_tablero': medida_editable(plantilla.ancho_tablero, plantilla.unidad_medida),
        'alto_tablero': medida_editable(plantilla.alto_tablero, plantilla.unidad_medida),
        'margen_corte': margen_en_mm(plantilla.margen_corte),
        'espesor_mm': plantilla.espesor_mm,
        'permitir_rotacion': plantilla.permitir_rotacion, 'piezas': piezas_como_csv(plantilla.piezas),
    }, instance=plantilla)
    if not validacion.is_valid():
        messages.error(request, 'Esta plantilla contiene datos incompatibles. Corrige los campos indicados antes de usarla.')
        return render(request, 'cutless/editar_plantilla.html', {'form': validacion, 'plantilla': plantilla})

    # Convertir dimensiones a la unidad de la plantilla
    unidad = plantilla.unidad_medida
    ancho_mostrar = medida_editable(plantilla.ancho_tablero, unidad)
    alto_mostrar = medida_editable(plantilla.alto_tablero, unidad)
    margen_mm = margen_en_mm(plantilla.margen_corte)
    
    # Preparar formulario con datos de la plantilla
    from django.forms import formset_factory
    PiezaFormSet = formset_factory(PiezaForm, extra=0, max_num=20)
    
    piezas_data = plantilla.get_piezas_list()
    pieza_formset = PiezaFormSet(initial=piezas_data, form_kwargs={'unidad_medida': unidad})
    
    tablero_form = TableroForm(user=request.user, initial={
        'ancho': ancho_mostrar,
        'alto': alto_mostrar,
        'espesor_mm': plantilla.espesor_mm,
        'unidad_medida': unidad,
        'permitir_rotacion': plantilla.permitir_rotacion,
        'margen_corte': margen_mm,
        'origen_medidas': TableroForm.firmar_origen(plantilla, request.user),
    })
    
    messages.info(request, f'📋 Plantilla "{plantilla.nombre}" cargada. Completa los datos y genera la optimización.')
    
    return render(request, 'cutless/index.html', {
        'tablero_form': tablero_form,
        'pieza_formset': pieza_formset,
        'materiales_data': _materiales_data_index(request.user, incluir_medidas=False),
        'plantilla_cargada': plantilla,
    })

