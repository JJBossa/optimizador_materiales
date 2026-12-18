from decimal import Decimal
from types import SimpleNamespace

from django import forms
from django.core import signing
from django.db.models import Q
from django.utils.functional import cached_property
from ..units import UNIDADES_CHOICES as OPCIONES_UNIDAD
from ..units import (
    CENTIMETROS_POR_UNIDAD, LADO_MAX_CM, LADO_PIEZA_MIN_CM, LADO_TABLERO_MIN_CM,
    margen_en_cm, margen_en_mm, medida_tablero_en_cm,
)
from .materials import MaterialSelect
from .nombres import NombreLimitadoField
from .numeros import (
    CantidadEntradaField, DecimalEntradaField, EspesorEntradaField, ImporteEntradaField, MedidaEntradaField,
)
from .piezas import NombrePiezaField

from ..materiales import precio_material_valido
from ..models import Material, Cliente, Proyecto
from ..permissions import usuario_tiene_permiso
from ..board_presets import CATALOGO, espesores_habituales, medida_valida
from ..espesor import espesor_para_entrada

class NombreOptimizacionForm(forms.Form):
    nombre_optimizacion = NombreLimitadoField(
        label='Nombre del trabajo (opcional)', required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control', 'id': 'nombre_optimizacion',
            'placeholder': 'Ej.: Mueble de cocina',
        }),
    )

    def __init__(self, *args, nombre_guardado=None, **kwargs):
        super().__init__(*args, **kwargs)
        if nombre_guardado is not None:
            campo = self.fields['nombre_optimizacion']
            campo.conservar(nombre_guardado)
            campo.initial = nombre_guardado

    def clean_nombre_optimizacion(self):
        nombre = self.cleaned_data['nombre_optimizacion']
        if nombre == self.fields['nombre_optimizacion'].nombre_guardado:
            return nombre
        return ' '.join(nombre.split())


class MedidasClarasMixin:
    minimo_cm = LADO_TABLERO_MIN_CM
    maximo_cm = LADO_MAX_CM
    origen_tablero = None
    objeto_medida = 'tablero'

    def configurar_medidas(self, unidad=None):
        self.unidad_medidas = unidad or (self.data.get('unidad_medida') if self.is_bound else self['unidad_medida'].value()) or 'cm'
        if self.unidad_medidas not in ('cm', 'm', 'mm', 'in', 'ft'):
            self.unidad_medidas = 'cm'
        for nombre in ('ancho', 'alto'):
            field = self.fields[nombre]
            field.error_messages['invalid'] = f'Escribe un número válido para el {nombre} del {self.objeto_medida}, en {self.unidad_medidas}.'
            field.widget.attrs['aria-describedby'] = f'{self.add_prefix(nombre)}_rango'
            field.help_text = self.ayuda_medidas()
            field.label = f'{nombre.capitalize()} del {self.objeto_medida} ({self.unidad_medidas})'
            if self.objeto_medida == 'tablero':
                from ..units import convertir_desde_cm
                ejemplo = convertir_desde_cm(122 if nombre == 'ancho' else 244, self.unidad_medidas)
                texto = format(ejemplo, '.6f').rstrip('0').rstrip('.').replace('.', ',')
                field.widget.attrs['placeholder'] = f'Ej.: {texto}'

    def ayuda_medidas(self):
        from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
        factor = Decimal(str(CENTIMETROS_POR_UNIDAD[self.unidad_medidas]))
        def limite(valor, redondeo):
            numero = (Decimal(str(valor)) / factor).quantize(Decimal('0.000001'), rounding=redondeo)
            return format(numero.normalize(), 'f').replace('.', ',')
        minimo = limite(self.minimo_cm, ROUND_CEILING)
        maximo = limite(self.maximo_cm, ROUND_FLOOR)
        return f'Rango permitido: de {minimo} a {maximo} {self.unidad_medidas} por lado.'

    def validar_medidas(self, cleaned_data, obligatorias=True):
        for nombre in ('ancho', 'alto'):
            if nombre in self.errors:
                continue
            valor = cleaned_data.get(nombre)
            if valor is None:
                if obligatorias:
                    self.add_error(nombre, f'Escribe el {nombre} del {self.objeto_medida} en {self.unidad_medidas}.')
                continue
            origen = self.origen_tablero
            cm = medida_tablero_en_cm(
                valor, self.unidad_medidas, getattr(origen, f'{nombre}_tablero', None),
                getattr(origen, 'unidad_medida', None),
            )
            if cm < self.minimo_cm - 1e-9 or cm > self.maximo_cm + 1e-9:
                ingresado = format(valor, '.12g').replace('.', ',')
                motivo = 'demasiado alto' if cm > self.maximo_cm else 'demasiado bajo'
                self.add_error(nombre, f'El {nombre} del {self.objeto_medida} es {motivo}: ingresaste {ingresado} {self.unidad_medidas}. {self.ayuda_medidas()} Revisa el valor o la unidad seleccionada.')
            else:
                cleaned_data[f'{nombre}_cm'] = cm
        return cleaned_data


class TableroForm(MedidasClarasMixin, NombreOptimizacionForm):
    origen_medidas = forms.CharField(required=False, widget=forms.HiddenInput)
    _sal_origen = 'cutless.origen_medidas'

    @classmethod
    def firmar_origen(cls, origen, usuario):
        medidas = {campo: getattr(origen, campo) for campo in (
            'ancho_tablero', 'alto_tablero', 'unidad_medida', 'margen_corte',
        )}
        medidas['espesor_mm'] = str(origen.espesor_mm) if origen.espesor_mm is not None else None
        medidas['material_id'] = getattr(origen, 'material_id', None)
        return signing.dumps((usuario.pk, medidas), salt=cls._sal_origen)

    def clean_origen_medidas(self):
        token = self.cleaned_data['origen_medidas']
        if not token or self.origen_tablero is not None:
            return None
        try:
            usuario_id, medidas = signing.loads(token, salt=self._sal_origen)
        except signing.BadSignature:
            raise forms.ValidationError('Vuelve a cargar los datos de origen y reintenta.') from None
        if usuario_id != getattr(self.usuario, 'pk', None):
            raise forms.ValidationError('Vuelve a cargar los datos de origen y reintenta.')
        if medidas.get('espesor_mm') is not None:
            medidas['espesor_mm'] = Decimal(medidas['espesor_mm'])
        return SimpleNamespace(**medidas)

    medida_habitual = forms.ChoiceField(required=False,
        choices=[('', 'Personalizado')] + [(clave, nombre) for clave, nombre, _, _ in CATALOGO],
        widget=forms.HiddenInput(attrs={'id': 'medida_habitual'}))
    UNIDADES_CHOICES = OPCIONES_UNIDAD
    
    @cached_property
    def medidas_habituales(self):
        from ..units import convertir_desde_cm
        unidad = self['unidad_medida'].value() or 'cm'
        if unidad not in dict(self.UNIDADES_CHOICES):
            unidad = 'cm'
        espesores = espesores_habituales()
        opciones = []
        for clave, nombre, ancho, alto in CATALOGO:
            ancho_unidad = convertir_desde_cm(ancho, unidad)
            alto_unidad = convertir_desde_cm(alto, unidad)
            espesor = espesores.get(clave)
            opciones.append(dict(
                clave=clave, nombre=nombre, ancho_cm=ancho, alto_cm=alto, unidad=unidad,
                ancho_texto=format(ancho_unidad, '.6f').rstrip('0').rstrip('.').replace('.', ','),
                alto_texto=format(alto_unidad, '.6f').rstrip('0').rstrip('.').replace('.', ','),
                espesor_texto=espesor_para_entrada(espesor) if espesor is not None else '',
            ))
        return opciones

    @property
    def ejemplo_unidad(self):
        medida = self.medidas_habituales[0]
        return (f"Escribe las medidas del tablero y de las piezas en {medida['unidad']}. "
                f"Ejemplo: un tablero de 122 × 244 cm se ingresa como {medida['ancho_texto']} × {medida['alto_texto']} {medida['unidad']}. "
                'El ancho de sierra siempre se ingresa en mm.')

    unidad_medida = forms.ChoiceField(
        label="Unidad de medida",
        choices=UNIDADES_CHOICES,
        initial='cm',
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'unidad_medida_selector',
            'onchange': 'actualizarLabelsUnidad()'
        }),
        help_text="Selecciona la unidad de medida"
    )
    
    ancho = MedidaEntradaField(
        label="Ancho del tablero",
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: 122',
            'id': 'ancho_tablero'
        }),
        help_text="Ingresa el ancho del tablero"
    )
    
    alto = MedidaEntradaField(
        label="Alto del tablero",
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: 244',
            'id': 'alto_tablero'
        }),
        help_text="Ingresa el alto del tablero"
    )
    
    espesor_mm = EspesorEntradaField(
        label='Espesor de tablero (mm)',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej.: 11,1'}),
    )

    permitir_rotacion = forms.BooleanField(
        label="Permitir girar las piezas",
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
            'id': 'permitir_rotacion'
        }),
        help_text="El cálculo puede girarlas 90°. Desactívalo si debes respetar la veta o el dibujo."
    )
    
    margen_corte = DecimalEntradaField(
        label="Margen de corte (kerf)",
        min_value=0,
        max_value=10,  # Máximo 10 mm
        error_messages={
            'min_value': 'El ancho de sierra no puede ser negativo. Rango permitido: de 0 a 10 mm; 0 significa sin separación.',
            'max_value': 'El ancho de sierra supera el máximo permitido de 10 mm. Revisa el valor; este campo siempre se expresa en mm.',
            'invalid': 'Escribe un número válido para el ancho de sierra, en mm.',
        },
        initial=3,  # 3 mm es un valor típico
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '3',
            'id': 'margen_corte',
            'aria-describedby': 'margen_corte_rango',
        }),
        help_text="Grosor de la hoja de sierra en milímetros (típicamente 2-4 mm)"
    )
    
    # Campos para sistema de costos
    material = forms.ModelChoiceField(
        label="Material/Tablero",
        queryset=Material.objects.none(),  # Se actualizará en __init__
        required=False,
        empty_label="Seleccionar material (opcional)",
        widget=MaterialSelect(attrs={
            'class': 'form-select',
            'id': 'material_select'
        }),
        help_text="Selecciona un material de tu biblioteca para calcular costos automáticamente"
    )
    
    precio_tablero = ImporteEntradaField(
        label="Precio por tablero",
        max_digits=10,
        decimal_places=2,
        required=False,
        min_value=0,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '0',
            'id': 'precio_tablero'
        }),
        help_text="Precio en pesos chilenos (se llena automáticamente si seleccionas un material)"
    )
    
    mano_obra = ImporteEntradaField(
        label="Mano de obra",
        max_digits=10,
        decimal_places=2,
        required=False,
        min_value=0,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '0',
            'id': 'mano_obra'
        }),
        help_text="Costo adicional de mano de obra (opcional)"
    )
    
    # Campo para asociar cliente (Fase 2)
    cliente = forms.ModelChoiceField(
        label="Cliente",
        queryset=None,  # Se inicializará en __init__
        required=False,
        empty_label="Sin cliente (opcional)",
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'cliente_select'
        }),
        help_text="Asocia esta optimización a un cliente"
    )
    
    # Campo para asociar proyecto (Fase 3)
    proyecto = forms.ModelChoiceField(
        label="Proyecto",
        queryset=None,  # Se inicializará en __init__
        required=False,
        empty_label="Sin proyecto (opcional)",
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'proyecto_select'
        }),
        help_text="Asocia esta optimización a un proyecto"
    )
    
    def datos_costos(self):
        if not self.puede_editar_costos:
            return {}
        datos = {campo: self.cleaned_data.get(campo) for campo in (
            'material', 'precio_tablero', 'mano_obra', 'cliente', 'proyecto',
        )}
        datos['mano_obra'] = datos['mano_obra'] or 0
        return datos

    def __init__(self, *args, origen_tablero=None, **kwargs):
        self.origen_tablero = origen_tablero
        user = kwargs.pop('user', None)
        self.usuario = user
        
        # Verificar si hay datos POST antes de llamar a super()
        # En Django, cuando se pasa TableroForm(request.POST), args[0] contiene los datos
        # Cuando se pasa TableroForm(user=request.user), args está vacío
        has_post_data = len(args) > 0 and args[0] is not None
        
        # Extraer initial si existe (para respetar valores pasados desde la vista)
        initial_from_kwargs = kwargs.pop('initial', None)
        
        # CORREGIDO: Guardar el valor inicial por defecto del margen de corte antes de llamar a super()
        # para poder comparar después si se estableció explícitamente
        margen_corte_default = 3.0  # Valor por defecto del campo
        
        super().__init__(*args, **kwargs)
        
        # Actualizar queryset de materiales PRIMERO para incluir los del usuario y predefinidos
        # Esto es necesario antes de aplicar valores iniciales
        # CORREGIDO: Definir materiales siempre para que esté disponible en todo el método
        if user:
            materiales = Material.objects.filter(
                Q(usuario=user) | Q(es_predefinido=True)
            ).order_by('-es_predefinido', 'nombre')
            self.fields['material'].queryset = materiales
        else:
            materiales = Material.objects.filter(es_predefinido=True)
            self.fields['material'].queryset = materiales
        
        # CORREGIDO: Rastrear qué campos se establecieron explícitamente desde initial_from_kwargs
        # También guardar los valores iniciales por defecto para comparar después
        valores_iniciales_por_defecto = {
            'margen_corte': self.fields['margen_corte'].initial,
            'permitir_rotacion': self.fields['permitir_rotacion'].initial,
        }
        campos_establecidos_explicitamente = set()
        
        # Si se pasó initial desde la vista, aplicarlo después de establecer el queryset
        if initial_from_kwargs:
            for field_name, value in initial_from_kwargs.items():
                if field_name in self.fields:
                    campos_establecidos_explicitamente.add(field_name)
                    # Convertir material a objeto si es necesario
                    if field_name == 'material' and value is not None:
                        try:
                            # Si value es un objeto Material, verificar que esté en el queryset
                            if isinstance(value, Material):
                                if value in materiales:
                                    self.fields[field_name].initial = value
                            # Si value es un ID (int o str), buscar el material
                            elif isinstance(value, (int, str)):
                                material_obj = Material.objects.get(pk=value)
                                if material_obj in materiales:
                                    self.fields[field_name].initial = material_obj
                        except (Material.DoesNotExist, ValueError, AttributeError):
                            # Si no se encuentra, no establecer initial
                            pass
                    else:
                        if field_name == 'permitir_rotacion':
                            if value is not None:
                                self.fields[field_name].initial = bool(value)
                        else:
                            self.fields[field_name].initial = value
            
            # Actualizar queryset de clientes
            if user:
                self.fields['cliente'].queryset = Cliente.objects.filter(usuario=user).order_by('nombre')
            else:
                self.fields['cliente'].queryset = Cliente.objects.none()
            
            # Actualizar queryset de proyectos
            if user:
                self.fields['proyecto'].queryset = Proyecto.objects.filter(usuario=user).order_by('-fecha_creacion')
            else:
                self.fields['proyecto'].queryset = Proyecto.objects.none()
        else:
            # Si no hay initial_from_kwargs, aún necesitamos establecer los querysets si hay user
            if user:
                self.fields['cliente'].queryset = Cliente.objects.filter(usuario=user).order_by('nombre')
                self.fields['proyecto'].queryset = Proyecto.objects.filter(usuario=user).order_by('-fecha_creacion')
            else:
                self.fields['cliente'].queryset = Cliente.objects.none()
                self.fields['proyecto'].queryset = Proyecto.objects.none()
        
        # Aplicar valores predeterminados del perfil del usuario (solo si no hay datos POST)
        # CORREGIDO: Solo aplicar predeterminados si el campo NO fue establecido explícitamente desde initial_from_kwargs
        if user and not has_post_data:
            try:
                perfil = user.perfil
                perfil.refresh_from_db()  # Asegurar que tenemos los valores más recientes
                
                # Unidad de medida predeterminada (solo si no se pasó en initial)
                if perfil.unidad_medida_predeterminada and 'unidad_medida' not in campos_establecidos_explicitamente:
                    # Normalizar unidad para compatibilidad
                    unidad = perfil.unidad_medida_predeterminada
                    if unidad == 'pulgadas':
                        unidad = 'in'
                    # Ahora el formulario soporta todas las unidades (cm, m, mm, in, ft)
                    # Verificar que la unidad esté en las opciones del formulario
                    if unidad in [choice[0] for choice in self.fields['unidad_medida'].choices]:
                        self.fields['unidad_medida'].initial = unidad
                    else:
                        # Si por alguna razón no está, usar cm como fallback
                        self.fields['unidad_medida'].initial = 'cm'
                
                # Margen de corte predeterminado (convertir de cm a mm)
                # CORREGIDO: Siempre aplicar el valor del perfil si no fue establecido explícitamente
                # La vista ya pasa el valor en initial_data, pero si por alguna razón no se pasó,
                # aplicar el valor del perfil directamente
                if perfil.margen_corte_predeterminado is not None:
                    # Solo aplicar si NO fue establecido explícitamente desde initial_from_kwargs
                    # Si la vista lo pasó, ya está establecido y no necesitamos hacer nada más
                    if 'margen_corte' not in campos_establecidos_explicitamente:
                        self.fields['margen_corte'].initial = margen_en_mm(perfil.margen_corte_predeterminado)

                # Rotación automática predeterminada
                if perfil.rotacion_automatica_predeterminada is not None and 'permitir_rotacion' not in campos_establecidos_explicitamente:
                    self.fields['permitir_rotacion'].initial = perfil.rotacion_automatica_predeterminada
                    
            except AttributeError:
                # Si el usuario no tiene perfil, usar valores por defecto
                pass
        elif not user:
            # Si no hay usuario, solo materiales predefinidos
            self.fields['cliente'].queryset = Cliente.objects.none()
            self.fields['proyecto'].queryset = Proyecto.objects.none()
    
        self.configurar_medidas()

        self.puede_editar_costos = usuario_tiene_permiso(user, 'puede_ver_historial_costos')
        if user and not self.puede_editar_costos:
            for campo in ('material', 'precio_tablero', 'mano_obra', 'cliente', 'proyecto'):
                self.fields.pop(campo)

    def clean(self):
        datos = super().clean()
        if self.origen_tablero is None:
            self.origen_tablero = datos.get('origen_medidas')
        self.validar_medidas(datos)
        if 'unidad_medida' in datos:
            datos['unidad_medida'] = self.unidad_medidas
        material = datos.get('material')
        if self.add_prefix('espesor_mm') not in self.data:
            # Los envíos antiguos no pueden borrar el valor ya guardado.
            origen = self.origen_tablero
            if origen is not None and (self.add_prefix('material') not in self.data
                    or getattr(origen, 'material_id', None) == getattr(material, 'pk', None)):
                datos['espesor_mm'] = getattr(origen, 'espesor_mm', None)
            else:
                datos['espesor_mm'] = material.espesor_mm if material else None
        if material and 'precio_tablero' in datos and datos['precio_tablero'] is None:
            if precio_material_valido(material.precio):
                datos['precio_tablero'] = material.precio
            else:
                self.add_error('precio_tablero', 'El precio del material es inválido. Ingresa un precio válido o corrige el material.')
        if 'margen_corte' in datos:
            margen = datos['margen_corte']
            origen = self.origen_tablero
            if margen is None:
                datos['margen_corte_cm'] = 0.3
            elif origen is not None and float(margen) == margen_en_mm(origen.margen_corte):
                datos['margen_corte_cm'] = origen.margen_corte
            else:
                datos['margen_corte_cm'] = margen_en_cm(margen)
        clave = datos.get('medida_habitual')
        if clave and 'ancho_cm' in datos and 'alto_cm' in datos:
            if not medida_valida(clave, datos['ancho_cm'], datos['alto_cm']):
                datos['medida_habitual'] = ''
        return datos

class PiezaForm(MedidasClarasMixin, forms.Form):
    minimo_cm = LADO_PIEZA_MIN_CM
    objeto_medida = 'pieza'

    nombre = NombrePiezaField(
        label="Nombre de la pieza",
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 1,
            'class': 'form-control',
            'placeholder': 'Ej: Puerta, Cajón, Estante'
        }),
        help_text="Opcional: identifica esta pieza"
    )
    ancho = MedidaEntradaField(
        label="Ancho (cm)",
        required=False,  # Hacerlo opcional
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ancho'
        })
    )
    alto = MedidaEntradaField(
        label="Alto (cm)",
        required=False,  # Hacerlo opcional
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Alto'
        })
    )
    cantidad = CantidadEntradaField(
        label="Cantidad",
        min_value=1,
        max_value=100,
        error_messages={
            'min_value': 'La cantidad debe ser de al menos 1 pieza por tipo.',
            'max_value': 'La cantidad máxima es de 100 piezas iguales por tipo. Reduce la cantidad antes de generar el plan.',
            'invalid': 'Escribe una cantidad entera de 1 a 100 piezas por tipo.',
        },
        initial=1,
        required=False,  # Hacerlo opcional
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '1'
        })
    )

    def __init__(self, *args, nombre_guardado=None, **kwargs):
        unidad = kwargs.pop('unidad_medida', None)
        super().__init__(*args, **kwargs)
        self.fields['nombre'].nombre_guardado = nombre_guardado
        self.configurar_medidas(unidad or (self.data.get('unidad_medida') if self.is_bound else 'cm') or 'cm')
        self.fields['cantidad'].widget.attrs['aria-describedby'] = f'{self.add_prefix("cantidad")}_rango'

    def clean(self):
        cleaned_data = super().clean()
        activa = any(self.data.get(self.add_prefix(nombre)) not in (None, '')
                     for nombre in ('nombre', 'ancho', 'alto', 'cantidad')) if self.is_bound else bool(cleaned_data)
        if activa:
            self.validar_medidas(cleaned_data)
            if cleaned_data.get('cantidad') is None and 'cantidad' not in self.errors:
                cleaned_data['cantidad'] = 1
        return cleaned_data
