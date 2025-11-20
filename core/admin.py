from django.contrib import admin
from .models import Categoria, Jugador, Evento, Asistencia

@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'edad_minima', 'edad_maxima', 'descripcion']
    search_fields = ['nombre']
    ordering = ['nombre']

@admin.register(Jugador)
class JugadorAdmin(admin.ModelAdmin):
    list_display = ['user', 'numero', 'categoria', 'activo', 'fecha_nacimiento']
    list_filter = ['categoria', 'activo']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'numero']
    ordering = ['numero']

@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'tipo', 'categoria', 'fecha', 'hora', 'ubicacion', 'responsable']
    list_filter = ['tipo', 'categoria', 'fecha']
    search_fields = ['nombre', 'ubicacion']
    ordering = ['-fecha', '-hora']

@admin.register(Asistencia)
class AsistenciaAdmin(admin.ModelAdmin):
    list_display = ['jugador', 'evento', 'estado', 'motivo', 'registrado_por']
    list_filter = ['estado', 'evento__categoria']
    search_fields = ['jugador__user__username', 'evento__nombre']
    ordering = ['-id']
