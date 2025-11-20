from django.urls import path
from . import views

app_name = 'directiva'

urlpatterns = [
    # Dashboard
    path('dashboard/', views.dashboard_directiva, name='dashboard_directiva'),
    
    # Listas
    path('jugadores/', views.lista_jugadores, name='lista_jugadores'),
    path('eventos/', views.lista_eventos, name='lista_eventos'),
    path('nominas/', views.lista_nominas, name='lista_nominas'),
    path('asistencias/', views.lista_asistencias, name='lista_asistencias'),
    
    # Exportaciones PDF
    path('exportar/jugadores/pdf/', views.exportar_jugadores_pdf, name='exportar_jugadores_pdf'),
    path('exportar/eventos/pdf/', views.exportar_eventos_pdf, name='exportar_eventos_pdf'),
    path('exportar/asistencias/pdf/', views.exportar_asistencias_pdf, name='exportar_asistencias_pdf'),
    path('exportar/nominas/pdf/', views.exportar_nominas_pdf, name='exportar_nominas_pdf'),
    path('exportar/certificado/<int:jugador_id>/', views.exportar_certificado_asistencia, name='exportar_certificado'),
    
    # Exportaciones Excel
    path('exportar/jugadores/excel/', views.exportar_jugadores_excel, name='exportar_jugadores_excel'),
    path('exportar/asistencias/excel/', views.exportar_asistencias_excel, name='exportar_asistencias_excel'),
]