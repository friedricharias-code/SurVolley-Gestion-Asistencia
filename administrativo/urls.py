from django.urls import path
from . import views

app_name = 'administrativo'

urlpatterns = [
    path('dashboard/', views.dashboard_administrativo, name='dashboard_administrativo'),
    path('exportar-jugadores/', views.exportar_jugadores, name='exportar_jugadores'),

    # Certificados
    path('certificados/', views.gestion_certificados, name='gestion_certificados'),
    path('certificados/<int:jugador_id>/pertenencia/', views.certificado_pertenencia, name='certificado_pertenencia'),
    path('certificados/<int:jugador_id>/participacion/', views.certificado_participacion, name='certificado_participacion'),
    path('certificados/masivos/pertenencia/', views.certificados_masivos_pertenencia, name='certificados_masivos_pertenencia'),
    path('certificados/masivos/participacion/', views.certificados_masivos_participacion, name='certificados_masivos_participacion'),

    # Personas
    path('personas/', views.gestion_personas, name='gestion_personas'),
    path('personas/crear/', views.jugador_crear, name='jugador_crear'),
    path('personas/<int:jugador_id>/', views.jugador_detalle, name='jugador_detalle'),
    path('personas/<int:jugador_id>/editar/', views.jugador_editar, name='jugador_editar'),
    path('personas/<int:jugador_id>/eliminar/', views.jugador_eliminar, name='jugador_eliminar'),
    path('personas/exportar/', views.exportar_jugadores, name='exportar_jugadores'),

    # Eventos
    path('eventos/', views.EventosListView.as_view(), name='eventos_list'),
    path('eventos/crear/', views.evento_crear, name='evento_crear'),
    path('eventos/<int:evento_id>/', views.evento_detalle, name='evento_detalle'),
    path('eventos/<int:evento_id>/editar/', views.evento_editar, name='evento_editar'),
    path('eventos/<int:evento_id>/eliminar/', views.evento_eliminar, name='evento_eliminar'),
]
