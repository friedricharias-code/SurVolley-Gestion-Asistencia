from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import RedirectView
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions

schema_view = get_schema_view(
    openapi.Info(
        title="SurVolley API - Sistema de Gestión de Club de Voleibol",
        default_version='v1',
        description="""
        # Documentación de la API REST - SurVolley
        
        Sistema completo de gestión para clubes de voleibol que permite administrar:
        
        - **Categorías**: Organización de jugadores por rangos de edad
        - **Jugadores**: Gestión completa de jugadores con información personal y deportiva
        - **Eventos**: Calendarización de entrenamientos, partidos, torneos y reuniones
        - **Asistencias**: Control de asistencia con justificativos y estadísticas
        - **Nóminas**: Gestión versionada de listas de jugadores para competencias
        
        ## Características principales
        
        - Autenticación mediante sesión Django o Basic Auth
        - Filtros avanzados en todos los endpoints
        - Estadísticas de asistencia por jugador y evento
        - Control de versiones para nóminas
        - Historial completo de cambios en nóminas
        - Paginación automática (20 elementos por página)
        
        ## Autenticación
        
        La API requiere autenticación. Puedes usar:
        - **Sesión Django**: Si ya iniciaste sesión en la aplicación web
        - **Basic Auth**: Para scripts o herramientas externas
        
        En Swagger UI, haz clic en **Authorize** para ingresar tus credenciales.
        
        ## Formato de datos
        
        - Fechas: `YYYY-MM-DD` (ISO 8601)
        - Horas: `HH:MM:SS` (formato 24 horas)
        - IDs: Números enteros
        - Estados de asistencia: `A` (Asiste), `F` (Falta), `J` (Justificado)
        
        ## Soporte
        
        Para más información o soporte técnico, contacta a: soporte@survolley.cl
        """,
        contact=openapi.Contact(
            email="soporte@survolley.cl",
            name="Soporte SurVolley"
        ),
        license=openapi.License(
            name="Uso Interno - Club SurVolley"
        ),
        terms_of_service="https://survolley.cl/terminos",
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
    patterns=[
        path('api/', include('core.api_urls')),
    ],
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('cuentas/', include('cuentas.urls', namespace='cuentas')),
    path('entrenador/', include('entrenador.urls', namespace='entrenador')),
    path('directiva/', include('directiva.urls', namespace='directiva')),
    path('administrativo/', include('administrativo.urls', namespace='administrativo')),
    path('api/', include(('core.api_urls', 'api'), namespace='api')),
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    path('', RedirectView.as_view(url='/cuentas/login/', permanent=False), name='home'),
]