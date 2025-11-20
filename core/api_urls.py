from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api_views

app_name = 'api'

router = DefaultRouter()
router.register('categorias', api_views.CategoriaViewSet, basename='categoria')
router.register('jugadores', api_views.JugadorViewSet, basename='jugador')
router.register('eventos', api_views.EventoViewSet, basename='evento')
router.register('asistencias', api_views.AsistenciaViewSet, basename='asistencia')
router.register('nominas', api_views.NominaViewSet, basename='nomina')

urlpatterns = [
    path('', include(router.urls)),
]


