from django.contrib import messages
from django.forms import formset_factory
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from ..forms import TableroForm, PiezaForm, NombreOptimizacionForm
from ..forms.piezas import BasePiezasFormSet
from ..models import Optimizacion
from ..pieces import parsear_piezas_desde_texto, serializar_piezas
from ..services import (
    enviar_notificacion,
    persistir_resultado_optimizacion,
    obtener_resultado_optimizacion,
    preparar_contexto_resultado,
)
from ..utils import (
    generar_grafico,
    mensaje_advertencia_piezas_no_colocadas,
    obtener_simbolo_unidad,
    pieza_cabe_en_tablero,
)
from ..units import margen_en_mm, medida_editable
from .common import _materiales_data_index, exigir_piezas_completas


def _avisar_errores_medidas(request, tablero_form, pieza_formset):
    if tablero_form.errors:
        detalles = [str(error) for errores in tablero_form.errors.values() for error in errores]
        messages.error(request, 'No se pudo generar el plan. ' + ' '.join(detalles))
    if pieza_formset.errors or pieza_formset.non_form_errors():
        detalles = [str(error) for error in pieza_formset.non_form_errors()]
        for numero, form in enumerate(pieza_formset.forms, 1):
            for errores in form.errors.values():
                detalles.extend(f'Pieza {numero}: {error}' for error in errores)
        messages.error(request, 'Revisa las piezas. ' + ' '.join(detalles))


def _ejecutar_con_aviso_error(request, funcion, *args, **kwargs):
    try:
        return funcion(*args, **kwargs)
    except Exception:
        enviar_notificacion(request, 'error', 'No se pudo completar el plan de corte',
                            'Ocurrió un problema al calcular o guardar el resultado. Inténtalo de nuevo.')
        raise


@require_http_methods(['GET', 'POST'])
def renombrar_optimizacion(request, pk):
    optimizacion = get_object_or_404(Optimizacion, pk=pk, usuario=request.user)
    volver = (reverse('cutless:historial') if request.GET.get('volver') == 'historial'
              else reverse('cutless:resultado', args=[pk]))
    form = NombreOptimizacionForm(
        request.POST if request.method == 'POST' else None, nombre_guardado=optimizacion.nombre,
    )
    if request.method == 'POST' and form.is_valid():
        if form.has_changed():
            optimizacion.nombre = form.cleaned_data['nombre_optimizacion']
            optimizacion.save(update_fields=['nombre'])
        messages.success(request, f'Nombre actualizado para {optimizacion.codigo}.')
        return redirect(volver)
    return render(request, 'cutless/renombrar_optimizacion.html',
        {'optimizacion':optimizacion, 'form':form, 'volver_url':volver})


def _avisar_sin_piezas(request, mensaje):
    # Esta explicación debe verse aunque los avisos opcionales estén desactivados.
    messages.error(request, mensaje)
    enviar_notificacion(request, 'error', 'No se pudo generar el plan de corte', mensaje,
                        mostrar_en_pantalla=False)


@exigir_piezas_completas
def editar_optimizacion(request, pk):
    """
    Permite editar una optimización existente.
    """
    optimizacion = get_object_or_404(Optimizacion, pk=pk, usuario=request.user)
    piezas_data = parsear_piezas_desde_texto(optimizacion.piezas, optimizacion.unidad_medida, estricto=True)
    materiales_data = _materiales_data_index(request.user)
    
    # Crear formset con solo 1 formulario extra vacío para edición
    PiezaFormSet = formset_factory(
        PiezaForm, formset=BasePiezasFormSet, extra=1, max_num=20, validate_max=True, absolute_max=20,
    )
    
    if request.method == "POST":
        tablero_form = TableroForm(
            request.POST, user=request.user, origen_tablero=optimizacion, nombre_guardado=optimizacion.nombre,
        )
        pieza_formset = PiezaFormSet(request.POST, piezas_guardadas=piezas_data)
        
        if tablero_form.is_valid() and pieza_formset.is_valid():
            # Obtener unidad seleccionada
            unidad = tablero_form.cleaned_data.get("unidad_medida", "cm")
            
            # Obtener valores en la unidad del usuario
            ancho_usuario = tablero_form.cleaned_data["ancho"]
            alto_usuario = tablero_form.cleaned_data["alto"]
            
            # Convertir a cm para cálculos internos
            ancho = tablero_form.cleaned_data["ancho_cm"]
            alto = tablero_form.cleaned_data["alto_cm"]

            permitir_rotacion = tablero_form.cleaned_data.get('permitir_rotacion', True)
            
            piezas = []
            piezas_con_nombre = []
            
            for form in pieza_formset:
                if form.cleaned_data and not form.cleaned_data.get('DELETE', False):
                    pieza_ancho = form.cleaned_data.get("ancho")
                    pieza_alto = form.cleaned_data.get("alto")
                    cantidad = form.cleaned_data.get("cantidad")
                    nombre = form.cleaned_data.get("nombre", "")
                    
                    if pieza_ancho and pieza_alto and cantidad:
                        if not nombre:
                            nombre = f"Pieza {len(piezas_con_nombre) + 1}"
                        
                        pieza_ancho_cm = form.cleaned_data["ancho_cm"]
                        pieza_alto_cm = form.cleaned_data["alto_cm"]
                        
                        if not pieza_cabe_en_tablero(
                            pieza_ancho_cm, pieza_alto_cm, ancho, alto,
                            permitir_rotacion=permitir_rotacion,
                        ):
                            simbolo = obtener_simbolo_unidad(unidad)
                            sug = ''
                            if (not permitir_rotacion and pieza_cabe_en_tablero(
                                pieza_ancho_cm, pieza_alto_cm, ancho, alto,
                                permitir_rotacion=True,
                            )):
                                sug = (
                                    ' Prueba activar «Rotación automática»: con rotación sí cabe como una sola pieza.'
                                )
                            messages.error(
                                request,
                                f"❌ La pieza «{nombre}» ({pieza_ancho}×{pieza_alto} {simbolo}) NO CABE "
                                f"como placas rectangulares en el tablero ({ancho_usuario}×{alto_usuario} {simbolo})."
                                f"{sug}"
                            )
                            return render(request, "cutless/editar_optimizacion.html", {
                                "tablero_form": tablero_form,
                                "pieza_formset": pieza_formset,
                                "optimizacion": optimizacion,
                                "materiales_data": materiales_data,
                            })
                        
                        piezas.append((pieza_ancho_cm, pieza_alto_cm, cantidad))
                        piezas_con_nombre.append({
                            'nombre': nombre,
                            'ancho': pieza_ancho,
                            'alto': pieza_alto,
                            'cantidad': cantidad
                        })
            
            if not piezas:
                messages.error(request, "❌ Debes agregar al menos una pieza con dimensiones válidas.")
                return render(request, "cutless/editar_optimizacion.html", {
                    "tablero_form": tablero_form,
                    "pieza_formset": pieza_formset,
                    "optimizacion": optimizacion,
                    "materiales_data": materiales_data,
                })
            
            datos = tablero_form.cleaned_data
            margen_corte_cm = datos['margen_corte_cm']
            originales = [
                {campo: pieza[campo] for campo in ('nombre', 'ancho', 'alto', 'cantidad')}
                for pieza in piezas_data
            ]
            if unidad == optimizacion.unidad_medida and piezas_con_nombre == originales:
                piezas_texto = optimizacion.piezas
            else:
                piezas_texto = serializar_piezas(piezas_con_nombre)

            espesor = datos['espesor_mm']
            medida_habitual = datos.get('medida_habitual', '')
            cambios_plan = {
                'nombre': datos['nombre_optimizacion'],
                'ancho_tablero': ancho,
                'alto_tablero': alto,
                'unidad_medida': unidad,
                'piezas': piezas_texto,
                'permitir_rotacion': permitir_rotacion,
                'margen_corte': margen_corte_cm,
                **tablero_form.datos_costos(),
            }
            if (
                espesor != optimizacion.espesor_mm
                and medida_habitual == (optimizacion.resultado_extra or {}).get('medida_habitual', '')
                and all(getattr(optimizacion, campo) == valor for campo, valor in cambios_plan.items())
            ):
                optimizacion.espesor_mm = espesor
                optimizacion.save(update_fields=['espesor_mm'])
                messages.success(request, 'Espesor actualizado.')
                if optimizacion.resultado_generado:
                    return redirect('cutless:resultado', pk=optimizacion.pk)
                return redirect('cutless:historial')

            # Extraer nombres de piezas para colores consistentes
            nombres_piezas = [p['nombre'] for p in piezas_con_nombre]
            
            # Generar nuevas imágenes
            imagenes_base64, aprovechamiento, info_desperdicio = _ejecutar_con_aviso_error(request, generar_grafico,
                piezas, ancho, alto, unidad, 
                permitir_rotacion=permitir_rotacion, 
                margen_corte=margen_corte_cm,
                nombres_piezas=nombres_piezas, incluir_png=False,
            )

            ncol = info_desperdicio.get('num_piezas_colocadas') or 0
            nsol = info_desperdicio.get('num_piezas_solicitadas') or 0
            if nsol > 0 and ncol == 0:
                warn = mensaje_advertencia_piezas_no_colocadas(info_desperdicio, unidad)
                _avisar_sin_piezas(request, warn or 'No se pudo colocar ninguna pieza en el tablero.')
                return render(request, "cutless/editar_optimizacion.html", {
                    "tablero_form": tablero_form,
                    "pieza_formset": pieza_formset,
                    "optimizacion": optimizacion,
                    "materiales_data": materiales_data,
                })

            warn_omitidas = mensaje_advertencia_piezas_no_colocadas(info_desperdicio, unidad)
            if warn_omitidas:
                messages.warning(request, warn_omitidas)

            for campo, valor in cambios_plan.items():
                setattr(optimizacion, campo, valor)
            optimizacion.espesor_mm = espesor
            _ejecutar_con_aviso_error(request, persistir_resultado_optimizacion,
                optimizacion,
                imagenes_base64,
                info_desperdicio,
                aprovechamiento,
                medida_habitual=medida_habitual,
            )

            messages.success(request, f"✅ Optimización actualizada exitosamente. Aprovechamiento: {aprovechamiento:.2f}%")

            # POST/Redirect/GET: recargar consulta el resultado, no repite el cálculo.
            return redirect('cutless:resultado', pk=optimizacion.pk)
        else:
            _avisar_errores_medidas(request, tablero_form, pieza_formset)
    else:
        # Cargar datos existentes en el formulario
        unidad_opt = getattr(optimizacion, 'unidad_medida', 'cm') or 'cm'
        ancho_mostrar = medida_editable(optimizacion.ancho_tablero, unidad_opt)
        alto_mostrar = medida_editable(optimizacion.alto_tablero, unidad_opt)
        
        # Crear formulario con datos iniciales
        initial_tablero = {
            'medida_habitual': (optimizacion.resultado_extra or {}).get('medida_habitual', ''),
            'unidad_medida': unidad_opt,
            'ancho': ancho_mostrar,
            'alto': alto_mostrar,
            'espesor_mm': optimizacion.espesor_mm,
            'permitir_rotacion': getattr(optimizacion, 'permitir_rotacion', True),
            'margen_corte': margen_en_mm(optimizacion.margen_corte),  # Convertir de cm a mm
            'material': getattr(optimizacion, 'material', None),
            'precio_tablero': getattr(optimizacion, 'precio_tablero', None),
            'mano_obra': getattr(optimizacion, 'mano_obra', 0),
            'cliente': getattr(optimizacion, 'cliente', None),
            'proyecto': getattr(optimizacion, 'proyecto', None),
        }
        tablero_form = TableroForm(
            initial=initial_tablero, user=request.user, nombre_guardado=optimizacion.nombre,
        )
        
        # Crear formset con datos iniciales
        # El formset ya tiene extra=1, así que solo pasamos las piezas existentes
        # El formset automáticamente agregará 1 formulario vacío adicional
        pieza_formset = PiezaFormSet(
            initial=piezas_data, piezas_guardadas=piezas_data, form_kwargs={'unidad_medida': unidad_opt},
        )
        
    return render(request, "cutless/editar_optimizacion.html", {
        "tablero_form": tablero_form,
        "pieza_formset": pieza_formset,
        "optimizacion": optimizacion,
        "materiales_data": materiales_data
    })

def index(request):
    # El administrador debe conservar el flujo normal de CutLess y entrar a Administración
    # a través del dashboard explícito, no como redirección forzada del flujo principal.

    # Limpiar mensajes antiguos al cargar el formulario por primera vez
    if request.method == "GET":
        storage = messages.get_messages(request)
        storage.used = True
    
    PiezaFormSet = formset_factory(PiezaForm, extra=1, max_num=20, validate_max=True, absolute_max=20)

    if request.method == "POST":
        tablero_form = TableroForm(request.POST, user=request.user)
        pieza_formset = PiezaFormSet(request.POST)

        if tablero_form.is_valid() and pieza_formset.is_valid():
            # Obtener unidad seleccionada
            unidad = tablero_form.cleaned_data.get("unidad_medida", "cm")
            
            # Obtener valores en la unidad del usuario
            ancho_usuario = tablero_form.cleaned_data["ancho"]
            alto_usuario = tablero_form.cleaned_data["alto"]
            
            # Convertir a cm para cálculos internos (mantener decimales)
            ancho = tablero_form.cleaned_data["ancho_cm"]
            alto = tablero_form.cleaned_data["alto_cm"]

            permitir_rotacion = tablero_form.cleaned_data.get('permitir_rotacion', True)

            piezas = []
            piezas_con_nombre = []
            
            for form in pieza_formset:
                # Verificar si el formulario tiene datos COMPLETOS
                if form.cleaned_data and not form.cleaned_data.get('DELETE', False):
                    # Obtener los valores
                    pieza_ancho = form.cleaned_data.get("ancho")
                    pieza_alto = form.cleaned_data.get("alto")
                    cantidad = form.cleaned_data.get("cantidad")
                    nombre = form.cleaned_data.get("nombre", "")
                    
                    # IMPORTANTE: Solo procesar si tiene ancho Y alto
                    if pieza_ancho and pieza_alto and cantidad:
                        # Si no hay nombre, asignar uno por defecto
                        if not nombre:
                            nombre = f"Pieza {len(piezas_con_nombre) + 1}"
                        
                        # Convertir piezas a cm para validación y cálculos (mantener decimales)
                        pieza_ancho_cm = form.cleaned_data["ancho_cm"]
                        pieza_alto_cm = form.cleaned_data["alto_cm"]
                        
                        if not pieza_cabe_en_tablero(
                            pieza_ancho_cm, pieza_alto_cm, ancho, alto,
                            permitir_rotacion=permitir_rotacion,
                        ):
                            simbolo = obtener_simbolo_unidad(unidad)
                            sug = ''
                            if (not permitir_rotacion and pieza_cabe_en_tablero(
                                pieza_ancho_cm, pieza_alto_cm, ancho, alto,
                                permitir_rotacion=True,
                            )):
                                sug = (
                                    ' Prueba activar «Rotación automática»: con rotación sí cabe como una sola pieza.'
                                )
                            messages.error(
                                request,
                                f"❌ La pieza «{nombre}» ({pieza_ancho}×{pieza_alto} {simbolo}) NO CABE "
                                f"como placas rectangulares en el tablero ({ancho_usuario}×{alto_usuario} {simbolo})."
                                f"{sug}"
                            )
                            return render(request, "cutless/index.html", {
                                "tablero_form": tablero_form,
                                "pieza_formset": pieza_formset,
                                "materiales_data": _materiales_data_index(request.user),
                            })
                        
                        # Guardar piezas en cm para cálculos
                        piezas.append((pieza_ancho_cm, pieza_alto_cm, cantidad))
                        piezas_con_nombre.append({
                            'nombre': nombre,
                            'ancho': pieza_ancho,  # Guardar valor original para mostrar
                            'alto': pieza_alto,  # Guardar valor original para mostrar
                            'cantidad': cantidad
                        })
            
            # Validar que haya al menos una pieza
            if not piezas:
                messages.error(request, "❌ Debes agregar al menos una pieza con dimensiones válidas.")
                return render(request, "cutless/index.html", {
                    "tablero_form": tablero_form,
                    "pieza_formset": pieza_formset,
                    "materiales_data": _materiales_data_index(request.user)
                })

            margen_corte_cm = tablero_form.cleaned_data['margen_corte_cm']

            costos = tablero_form.datos_costos()

            # Extraer nombres de piezas para colores consistentes
            nombres_piezas = [p['nombre'] for p in piezas_con_nombre]
            
            # Generar TODAS las imágenes, aprovechamiento Y desperdicio
            imagenes_base64, aprovechamiento, info_desperdicio = _ejecutar_con_aviso_error(request, generar_grafico,
                piezas, ancho, alto, unidad, 
                permitir_rotacion=permitir_rotacion, 
                margen_corte=margen_corte_cm,
                nombres_piezas=nombres_piezas, incluir_png=False,
            )

            ncol = info_desperdicio.get('num_piezas_colocadas') or 0
            nsol = info_desperdicio.get('num_piezas_solicitadas') or 0
            if nsol > 0 and ncol == 0:
                warn = mensaje_advertencia_piezas_no_colocadas(info_desperdicio, unidad)
                _avisar_sin_piezas(request, warn or 'No se pudo colocar ninguna pieza en el tablero.')
                return render(request, "cutless/index.html", {
                    "tablero_form": tablero_form,
                    "pieza_formset": pieza_formset,
                    "materiales_data": _materiales_data_index(request.user),
                })

            warn_omitidas = mensaje_advertencia_piezas_no_colocadas(info_desperdicio, unidad)
            if warn_omitidas:
                messages.warning(request, warn_omitidas)
            
            
            # Obtener número de tableros
            num_tableros = len(info_desperdicio['info_tableros'])

            # Guardar en BD (ahora con nombres y costos)
            piezas_texto = serializar_piezas(piezas_con_nombre)
            
            optimizacion = Optimizacion(
                usuario=request.user,
                nombre=tablero_form.cleaned_data['nombre_optimizacion'],
                ancho_tablero=ancho,  # Guardado en cm
                alto_tablero=alto,  # Guardado en cm
                espesor_mm=tablero_form.cleaned_data['espesor_mm'],
                unidad_medida=unidad,  # Guardar unidad original
                piezas=piezas_texto,
                **costos,
                aprovechamiento_total=aprovechamiento,
                permitir_rotacion=permitir_rotacion,
                margen_corte=margen_corte_cm,
                num_tableros=num_tableros,
            )

            _ejecutar_con_aviso_error(request, persistir_resultado_optimizacion,
                optimizacion,
                imagenes_base64,
                info_desperdicio,
                aprovechamiento,
                medida_habitual=tablero_form.cleaned_data.get('medida_habitual', ''),
            )

            # Enviar notificación de optimización completada (cuando se crea desde index)
            enviar_notificacion(
                request,
                'optimizacion_completada',
                'Optimización Completada',
                f'Tu optimización {optimizacion.codigo} ha sido completada exitosamente con un aprovechamiento del {aprovechamiento:.2f}%.',
                {'optimizacion_id': optimizacion.id, 'aprovechamiento': aprovechamiento}
            )
            
            return redirect('cutless:resultado', pk=optimizacion.pk)
        else:
            # Mostrar errores de validación
            _avisar_errores_medidas(request, tablero_form, pieza_formset)
            
    else:
        # Preparar valores iniciales desde el perfil del usuario (solo optimización)
        initial_data = {}
        try:
            # Refrescar el perfil desde la base de datos para obtener los valores más recientes
            perfil = request.user.perfil
            perfil.refresh_from_db()
            
            # Unidad de medida predeterminada
            if perfil.unidad_medida_predeterminada:
                # Normalizar unidad para compatibilidad
                unidad = perfil.unidad_medida_predeterminada
                if unidad == 'pulgadas':
                    unidad = 'in'
                initial_data['unidad_medida'] = unidad
            
            # Rotación automática predeterminada
            if perfil.rotacion_automatica_predeterminada is not None:
                initial_data['permitir_rotacion'] = perfil.rotacion_automatica_predeterminada
                
        except AttributeError:
            # Si el usuario no tiene perfil, usar valores por defecto
            pass
        
        # Crear formulario con valores iniciales
        # CORREGIDO: Siempre pasar initial_data, incluso si está vacío, para que el formulario pueda aplicar valores predeterminados
        tablero_form = TableroForm(initial=initial_data, user=request.user)
        pieza_formset = PiezaFormSet(form_kwargs={'unidad_medida': tablero_form['unidad_medida'].value() or 'cm'})
        
    return render(request, "cutless/index.html", {
        "tablero_form": tablero_form,
        "pieza_formset": pieza_formset,
        "materiales_data": _materiales_data_index(request.user)
    })

@exigir_piezas_completas
def resultado_view(request, pk):
    """Muestra el resultado guardado del propietario; la creación se procesa en Inicio."""
    optimizacion = get_object_or_404(Optimizacion, pk=pk, usuario=request.user)
    imagenes_base64, _, info_desperdicio = obtener_resultado_optimizacion(
        optimizacion,
        persistir_si_falta=True,
        generar_imagenes=False,
    )
    contexto = preparar_contexto_resultado(
        optimizacion,
        imagenes_base64,
        info_desperdicio,
    )
    contexto['numero_lista'] = optimizacion.correlativo
    return render(request, "cutless/resultado.html", contexto)


@exigir_piezas_completas
def duplicar_optimizacion(request, pk):
    """
    Duplica una optimización existente y carga sus datos en el formulario.
    """
    optimizacion = get_object_or_404(Optimizacion, pk=pk, usuario=request.user)
    
    piezas_data = parsear_piezas_desde_texto(optimizacion.piezas, optimizacion.unidad_medida, estricto=True)

    # Crear formset con los datos de la optimización
    PiezaFormSet = formset_factory(PiezaForm, extra=0, max_num=20)
    
    # Obtener unidad de la optimización (o 'cm' por defecto para datos antiguos)
    unidad_original = getattr(optimizacion, 'unidad_medida', 'cm')
    
    # Convertir dimensiones de cm a la unidad original para mostrar
    ancho_mostrar = medida_editable(optimizacion.ancho_tablero, unidad_original)
    alto_mostrar = medida_editable(optimizacion.alto_tablero, unidad_original)
    
    # El texto de piezas ya conserva la unidad ingresada; solo el tablero está en cm.
    
    # Crear formularios con datos prellenados
    tablero_form = TableroForm(initial={
        'nombre_optimizacion': optimizacion.nombre,
        'medida_habitual': (optimizacion.resultado_extra or {}).get('medida_habitual', ''),
        'ancho': ancho_mostrar,
        'alto': alto_mostrar,
        'espesor_mm': optimizacion.espesor_mm,
        'unidad_medida': unidad_original,
        'permitir_rotacion': optimizacion.permitir_rotacion,
        'margen_corte': margen_en_mm(optimizacion.margen_corte),
        'origen_medidas': TableroForm.firmar_origen(optimizacion, request.user),
        'material': optimizacion.material_id,
        'precio_tablero': optimizacion.precio_tablero,
        'mano_obra': optimizacion.mano_obra,
        'cliente': optimizacion.cliente_id,
        'proyecto': optimizacion.proyecto_id,
    }, user=request.user)
    campo_nombre = tablero_form.fields['nombre_optimizacion']
    if campo_nombre.supera_limite(optimizacion.nombre):
        campo_nombre.help_text += ' Acorta el nombre original o déjalo vacío para guardar la copia.'
    
    pieza_formset = PiezaFormSet(initial=piezas_data, form_kwargs={'unidad_medida': tablero_form['unidad_medida'].value() or 'cm'})
    
    # Usar el número de visualización calculado (igual que se muestra en historial)
    # Esto asegura que el mensaje muestre el mismo número que se ve en la pantalla
    messages.info(request, f"📋 Cargando datos de la optimización {optimizacion.codigo}. Puedes modificarlos antes de calcular.")
    
    return render(request, "cutless/index.html", {
        "tablero_form": tablero_form,
        "pieza_formset": pieza_formset,
        "materiales_data": _materiales_data_index(request.user),
        "duplicando": True,
        "optimizacion_original": optimizacion
    })

