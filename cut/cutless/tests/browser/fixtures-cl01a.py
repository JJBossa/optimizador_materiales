"""Crea datos sintéticos para el recorrido CL-01A en SQLite desechable."""

import json
import os
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.urls import reverse

from cutless.models import Material, Optimizacion


if settings.CUTLESS_ENV != 'development' or settings.DATABASES['default']['ENGINE'] != 'django.db.backends.sqlite3':
    raise SystemExit('CL-01A requiere SQLite local en desarrollo.')
if User.objects.exists() or Material.objects.exists():
    raise SystemExit('CL-01A requiere una base vacía y desechable.')

password = os.environ['CUTLESS_TEST_PASSWORD']
call_command('crear_materiales_predefinidos')
rutas = {
    'login': reverse('usuarios:login'),
    'inicio': reverse('cutless:index'),
    'materiales': {
        nombre: reverse('cutless:editar_material', args=[Material.objects.get(nombre=nombre).pk])
        for nombre in ('OSB', 'Tablero')
    },
    'usuarios': {},
}
for con_costos in (True, False):
    clave = 'costos' if con_costos else 'sin_costos'
    nombre = f'cl01a_{clave}'
    crear = User.objects.create_superuser if con_costos else User.objects.create_user
    usuario = crear(nombre, password=password)
    perfil = usuario.perfil
    perfil.tutorial_completado = True
    perfil.puede_ver_historial_costos = con_costos
    perfil.preferencias_menu = {'_inicio_completado': True}
    perfil.save(update_fields=['tutorial_completado', 'puede_ver_historial_costos', 'preferencias_menu'])
    plan = Optimizacion.objects.create(
        usuario=usuario, nombre='Plan histórico CL-01A', ancho_tablero=122, alto_tablero=244,
        piezas='Pieza,40,50,1', espesor_mm=Decimal('8.4'), resultado_extra={'medida_habitual': 'osb-122x244'},
    )
    rutas['usuarios'][clave] = {
        'nombre': nombre,
        'editar': reverse('cutless:editar_optimizacion', args=[plan.pk]),
        'duplicar': reverse('cutless:duplicar_optimizacion', args=[plan.pk]),
    }

material = Material.objects.create(
    usuario_id=User.objects.get(username='cl01a_costos').pk, nombre='OSB privado CL-01A',
    ancho=122, alto=244, espesor_mm=Decimal('22.9'), precio=Decimal('459876'),
)
rutas['material_privado'] = str(material.pk)
with Path(os.environ['CUTLESS_TEST_FIXTURE']).open('x', encoding='utf-8') as salida:
    json.dump(rutas, salida)
