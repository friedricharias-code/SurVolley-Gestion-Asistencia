from django.urls import path
from . import views

app_name = 'entrenador'

urlpatterns = [
    # Dashboard
    path('dashboard/', views.dashboard_entrenador, name='dashboard_entrenador'),

    # Eventos
    path('eventos/', views.EventosListView.as_view(), name='eventos_list'),
    path('eventos/crear/', views.evento_crear, name='evento_crear'),
    path('eventos/<int:evento_id>/', views.evento_detalle, name='evento_detalle'),
    path('eventos/<int:evento_id>/editar/', views.evento_editar, name='evento_editar'),
    path('eventos/<int:evento_id>/eliminar/', views.evento_eliminar, name='evento_eliminar'),

    # Check-in (Asistencia)
    path('checkin/', views.checkin_evento, name='checkin_evento'),
    path('checkin/<int:evento_id>/', views.checkin_evento, name='checkin_evento_con_id'),

    # Nóminas - AGREGAR ESTAS LÍNEAS
    path('nominas/', views.NominasListView.as_view(), name='nominas_list'),
    path('nominas/crear/', views.nomina_crear, name='nomina_crear'),
    path('nominas/<int:nomina_id>/', views.nomina_detalle, name='nomina_detalle'),
    path('nominas/<int:nomina_id>/activar/', views.nomina_activar, name='nomina_activar'),
    path('nominas/<int:nomina_id>/historial/', views.nomina_historial, name='nomina_historial'),
    path('nominas/<int:nomina_id>/exportar-pdf/', views.nomina_exportar_pdf, name='nomina_exportar_pdf'),
    path('nominas/<int:nomina_id>/agregar-jugador/', views.nomina_agregar_jugador, name='nomina_agregar_jugador'),
    path('nominas/detalle/<int:detalle_id>/quitar/', views.nomina_quitar_jugador, name='nomina_quitar_jugador'),
]
