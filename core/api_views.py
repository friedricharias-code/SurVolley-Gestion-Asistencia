from django.db import transaction
from django.db.models import Max, Q
from django.utils import timezone
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import (
    Categoria,
    Jugador,
    Evento,
    Asistencia,
    Nomina,
    NominaDetalle,
    NominaHistorial,
)
from .serializers import (
    CategoriaSerializer,
    JugadorSerializer,
    EventoSerializer,
    AsistenciaSerializer,
    NominaSerializer,
    NominaHistorialSerializer,
)


class CategoriaViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar categorías de jugadores.
    
    Las categorías agrupan jugadores por rangos de edad y se utilizan como filtro
    global en dashboards y reportes.
    """
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Listar todas las categorías",
        operation_description="Obtiene una lista paginada de todas las categorías registradas en el sistema.",
        tags=['Categorías'],
        responses={
            200: openapi.Response(
                description="Lista de categorías",
                schema=CategoriaSerializer(many=True)
            ),
            401: openapi.Response(description="No autenticado")
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Obtener detalle de una categoría",
        operation_description="Retorna los detalles completos de una categoría específica.",
        tags=['Categorías'],
        responses={
            200: openapi.Response(
                description="Detalle de la categoría",
                schema=CategoriaSerializer()
            ),
            404: openapi.Response(description="Categoría no encontrada")
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Crear una nueva categoría",
        operation_description="""
        Crea una nueva categoría en el sistema.
        
        **Campos requeridos:**
        - `nombre`: Nombre único de la categoría (ej: "Sub-18", "Juvenil")
        - `edad_minima`: Edad mínima para la categoría (opcional)
        - `edad_maxima`: Edad máxima para la categoría (opcional)
        - `descripcion`: Descripción adicional (opcional)
        """,
        tags=['Categorías'],
        request_body=CategoriaSerializer,
        responses={
            201: openapi.Response(
                description="Categoría creada exitosamente",
                schema=CategoriaSerializer()
            ),
            400: openapi.Response(description="Datos inválidos")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Actualizar una categoría",
        operation_description="Actualiza los datos de una categoría existente.",
        tags=['Categorías'],
        request_body=CategoriaSerializer,
        responses={
            200: openapi.Response(
                description="Categoría actualizada",
                schema=CategoriaSerializer()
            ),
            400: openapi.Response(description="Datos inválidos"),
            404: openapi.Response(description="Categoría no encontrada")
        }
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Eliminar una categoría",
        operation_description="Elimina una categoría del sistema. Esta acción no se puede deshacer.",
        tags=['Categorías'],
        responses={
            204: openapi.Response(description="Categoría eliminada"),
            404: openapi.Response(description="Categoría no encontrada")
        }
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class JugadorViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar jugadores del club.
    
    Permite realizar operaciones CRUD completas sobre jugadores, con filtros
    avanzados y acceso a estadísticas de asistencia.
    """
    queryset = Jugador.objects.select_related('user', 'categoria')
    serializer_class = JugadorSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        categoria_id = self.request.query_params.get('categoria')
        activo = self.request.query_params.get('activo')
        search = self.request.query_params.get('search')

        if categoria_id:
            queryset = queryset.filter(categoria_id=categoria_id)

        if activo is not None:
            if activo.lower() in ['true', '1']:
                queryset = queryset.filter(activo=True)
            elif activo.lower() in ['false', '0']:
                queryset = queryset.filter(activo=False)

        if search:
            queryset = queryset.filter(
                Q(user__first_name__icontains=search) |
                Q(user__last_name__icontains=search) |
                Q(rut__icontains=search) |
                Q(numero__icontains=search)
            )

        return queryset

    @swagger_auto_schema(
        operation_summary="Listar jugadores",
        operation_description="""
        Obtiene una lista paginada de jugadores con filtros opcionales.
        
        **Parámetros de consulta:**
        - `categoria`: ID de categoría para filtrar jugadores
        - `activo`: `true` o `false` para filtrar por estado activo/inactivo
        - `search`: Búsqueda por nombre, apellido, RUT o número de camiseta
        
        **Ejemplos:**
        - `/api/jugadores/?activo=true` - Solo jugadores activos
        - `/api/jugadores/?categoria=1&activo=true` - Jugadores activos de una categoría
        - `/api/jugadores/?search=Juan` - Buscar por nombre
        """,
        tags=['Jugadores'],
        manual_parameters=[
            openapi.Parameter(
                'categoria',
                openapi.IN_QUERY,
                description="ID de la categoría",
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                'activo',
                openapi.IN_QUERY,
                description="Filtrar por estado activo (true/false)",
                type=openapi.TYPE_BOOLEAN
            ),
            openapi.Parameter(
                'search',
                openapi.IN_QUERY,
                description="Búsqueda por nombre, apellido, RUT o número",
                type=openapi.TYPE_STRING
            ),
        ],
        responses={
            200: openapi.Response(
                description="Lista de jugadores",
                schema=JugadorSerializer(many=True)
            )
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Obtener detalle de un jugador",
        operation_description="Retorna los detalles completos de un jugador, incluyendo información del usuario asociado y categoría.",
        tags=['Jugadores'],
        responses={
            200: openapi.Response(
                description="Detalle del jugador",
                schema=JugadorSerializer()
            ),
            404: openapi.Response(description="Jugador no encontrado")
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Crear un nuevo jugador",
        operation_description="""
        Crea un nuevo jugador en el sistema.
        
        **Campos requeridos:**
        - `user_id`: ID del usuario existente (debe estar creado previamente)
        - `numero`: Número de camiseta del jugador
        - `categoria`: ID de la categoría (opcional)
        - `rut`: RUT del jugador (opcional, único)
        - `fecha_nacimiento`: Fecha de nacimiento (opcional, formato YYYY-MM-DD)
        - `telefono`: Teléfono de contacto (opcional)
        - `direccion`: Dirección (opcional)
        - `activo`: Estado activo/inactivo (default: true)
        """,
        tags=['Jugadores'],
        request_body=JugadorSerializer,
        responses={
            201: openapi.Response(
                description="Jugador creado exitosamente",
                schema=JugadorSerializer()
            ),
            400: openapi.Response(description="Datos inválidos")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Actualizar un jugador",
        operation_description="Actualiza los datos de un jugador existente.",
        tags=['Jugadores'],
        request_body=JugadorSerializer,
        responses={
            200: openapi.Response(
                description="Jugador actualizado",
                schema=JugadorSerializer()
            ),
            400: openapi.Response(description="Datos inválidos"),
            404: openapi.Response(description="Jugador no encontrado")
        }
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Eliminar un jugador",
        operation_description="Elimina un jugador del sistema. Esta acción no se puede deshacer.",
        tags=['Jugadores'],
        responses={
            204: openapi.Response(description="Jugador eliminado"),
            404: openapi.Response(description="Jugador no encontrado")
        }
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Obtener estadísticas de asistencia de un jugador",
        operation_description="""
        Retorna estadísticas completas de asistencia para un jugador específico.
        
        **Datos retornados:**
        - `total_asistencias`: Total de eventos registrados
        - `total_presentes`: Cantidad de asistencias confirmadas (estado 'A')
        - `total_faltas`: Cantidad de faltas (estado 'F')
        - `total_justificados`: Cantidad de faltas justificadas (estado 'J')
        - `porcentaje_asistencia`: Porcentaje de asistencia calculado
        
        **Ejemplo de respuesta:**
        ```json
        {
            "total_asistencias": 25,
            "total_presentes": 20,
            "total_faltas": 3,
            "total_justificados": 2,
            "porcentaje_asistencia": 80.0
        }
        ```
        """,
        tags=['Jugadores'],
        responses={
            200: openapi.Response(
                description="Estadísticas de asistencia",
                examples={
                    "application/json": {
                        "total_asistencias": 25,
                        "total_presentes": 20,
                        "total_faltas": 3,
                        "total_justificados": 2,
                        "porcentaje_asistencia": 80.0
                    }
                }
            ),
            404: openapi.Response(description="Jugador no encontrado")
        }
    )
    @action(detail=True, methods=['get'])
    def estadisticas(self, request, pk=None):
        jugador = self.get_object()
        asistencias = Asistencia.objects.filter(jugador=jugador)
        total = asistencias.count()
        presentes = asistencias.filter(estado='A').count()
        faltas = asistencias.filter(estado='F').count()
        justificados = asistencias.filter(estado='J').count()
        porcentaje = round((presentes / total * 100), 1) if total > 0 else 0

        data = {
            'total_asistencias': total,
            'total_presentes': presentes,
            'total_faltas': faltas,
            'total_justificados': justificados,
            'porcentaje_asistencia': porcentaje,
        }
        return Response(data)


class EventoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar eventos del club.
    
    Los eventos pueden ser entrenamientos, partidos, torneos o reuniones.
    Cada evento está asociado a una categoría y puede tener una nómina vinculada.
    """
    queryset = Evento.objects.select_related('categoria', 'responsable', 'nomina')
    serializer_class = EventoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        categoria_id = self.request.query_params.get('categoria')
        tipo = self.request.query_params.get('tipo')
        fecha_filtro = self.request.query_params.get('fecha')
        today = timezone.now().date()

        if categoria_id:
            queryset = queryset.filter(categoria_id=categoria_id)

        if tipo:
            queryset = queryset.filter(tipo=tipo)

        if fecha_filtro == 'proximos':
            queryset = queryset.filter(fecha__gte=today)
        elif fecha_filtro == 'pasados':
            queryset = queryset.filter(fecha__lt=today)

        return queryset

    def perform_create(self, serializer):
        serializer.save(creado_por=self.request.user)

    @swagger_auto_schema(
        operation_summary="Listar eventos",
        operation_description="""
        Obtiene una lista paginada de eventos con filtros opcionales.
        
        **Parámetros de consulta:**
        - `categoria`: ID de categoría para filtrar eventos
        - `tipo`: Tipo de evento - `E` (Entrenamiento), `P` (Partido), `T` (Torneo), `R` (Reunión)
        - `fecha`: `proximos` para eventos futuros, `pasados` para eventos anteriores
        
        **Ejemplos:**
        - `/api/eventos/?fecha=proximos` - Solo eventos futuros
        - `/api/eventos/?tipo=E&categoria=1` - Entrenamientos de una categoría
        """,
        tags=['Eventos'],
        manual_parameters=[
            openapi.Parameter(
                'categoria',
                openapi.IN_QUERY,
                description="ID de la categoría",
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                'tipo',
                openapi.IN_QUERY,
                description="Tipo de evento: E (Entrenamiento), P (Partido), T (Torneo), R (Reunión)",
                type=openapi.TYPE_STRING,
                enum=['E', 'P', 'T', 'R']
            ),
            openapi.Parameter(
                'fecha',
                openapi.IN_QUERY,
                description="Filtrar por fecha: 'proximos' o 'pasados'",
                type=openapi.TYPE_STRING,
                enum=['proximos', 'pasados']
            ),
        ],
        responses={
            200: openapi.Response(
                description="Lista de eventos",
                schema=EventoSerializer(many=True)
            )
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Obtener detalle de un evento",
        operation_description="Retorna los detalles completos de un evento, incluyendo información de categoría, responsable y nómina asociada.",
        tags=['Eventos'],
        responses={
            200: openapi.Response(
                description="Detalle del evento",
                schema=EventoSerializer()
            ),
            404: openapi.Response(description="Evento no encontrado")
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Crear un nuevo evento",
        operation_description="""
        Crea un nuevo evento en el sistema.
        
        **Campos requeridos:**
        - `nombre`: Nombre del evento
        - `tipo`: Tipo de evento (`E`, `P`, `T`, `R`)
        - `fecha`: Fecha del evento (formato YYYY-MM-DD)
        - `hora`: Hora del evento (formato HH:MM:SS)
        - `ubicacion`: Ubicación del evento
        - `categoria`: ID de la categoría
        
        **Campos opcionales:**
        - `nomina`: ID de la nómina asociada
        - `responsable`: ID del usuario responsable
        - `descripcion`: Descripción adicional
        
        El campo `creado_por` se asigna automáticamente al usuario autenticado.
        """,
        tags=['Eventos'],
        request_body=EventoSerializer,
        responses={
            201: openapi.Response(
                description="Evento creado exitosamente",
                schema=EventoSerializer()
            ),
            400: openapi.Response(description="Datos inválidos")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Actualizar un evento",
        operation_description="Actualiza los datos de un evento existente.",
        tags=['Eventos'],
        request_body=EventoSerializer,
        responses={
            200: openapi.Response(
                description="Evento actualizado",
                schema=EventoSerializer()
            ),
            400: openapi.Response(description="Datos inválidos"),
            404: openapi.Response(description="Evento no encontrado")
        }
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Eliminar un evento",
        operation_description="Elimina un evento del sistema. Esta acción no se puede deshacer.",
        tags=['Eventos'],
        responses={
            204: openapi.Response(description="Evento eliminado"),
            404: openapi.Response(description="Evento no encontrado")
        }
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Obtener estadísticas de asistencia de un evento",
        operation_description="""
        Retorna estadísticas completas de asistencia para un evento específico.
        
        **Datos retornados:**
        - `total_jugadores`: Total de jugadores registrados en el evento
        - `presentes`: Cantidad de jugadores presentes (estado 'A')
        - `faltas`: Cantidad de faltas (estado 'F')
        - `justificados`: Cantidad de faltas justificadas (estado 'J')
        - `sin_marcar`: Cantidad de jugadores sin asistencia marcada
        - `porcentaje_asistencia`: Porcentaje de asistencia calculado
        
        **Ejemplo de respuesta:**
        ```json
        {
            "total_jugadores": 15,
            "presentes": 12,
            "faltas": 2,
            "justificados": 1,
            "sin_marcar": 0,
            "porcentaje_asistencia": 80.0
        }
        ```
        """,
        tags=['Eventos'],
        responses={
            200: openapi.Response(
                description="Estadísticas de asistencia del evento",
                examples={
                    "application/json": {
                        "total_jugadores": 15,
                        "presentes": 12,
                        "faltas": 2,
                        "justificados": 1,
                        "sin_marcar": 0,
                        "porcentaje_asistencia": 80.0
                    }
                }
            ),
            404: openapi.Response(description="Evento no encontrado")
        }
    )
    @action(detail=True, methods=['get'])
    def estadisticas(self, request, pk=None):
        evento = self.get_object()
        asistencias = evento.asistencias.all()
        total = asistencias.count()
        presentes = asistencias.filter(estado='A').count()
        faltas = asistencias.filter(estado='F').count()
        justificados = asistencias.filter(estado='J').count()
        sin_marcar = asistencias.filter(Q(estado__isnull=True) | Q(estado='')).count()
        porcentaje = round((presentes / total * 100), 1) if total > 0 else 0

        data = {
            'total_jugadores': total,
            'presentes': presentes,
            'faltas': faltas,
            'justificados': justificados,
            'sin_marcar': sin_marcar,
            'porcentaje_asistencia': porcentaje,
        }
        return Response(data)


class AsistenciaViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar asistencias de jugadores a eventos.
    
    Permite registrar y consultar asistencias con estados: Asiste (A), Falta (F),
    o Justificado (J). Cada asistencia puede incluir un justificativo (archivo).
    """
    queryset = Asistencia.objects.select_related('jugador__user', 'evento', 'jugador__categoria')
    serializer_class = AsistenciaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        jugador_id = self.request.query_params.get('jugador')
        evento_id = self.request.query_params.get('evento')
        estado = self.request.query_params.get('estado')

        if jugador_id:
            queryset = queryset.filter(jugador_id=jugador_id)
        if evento_id:
            queryset = queryset.filter(evento_id=evento_id)
        if estado:
            queryset = queryset.filter(estado=estado)

        return queryset

    def perform_create(self, serializer):
        serializer.save(registrado_por=self.request.user)

    @swagger_auto_schema(
        operation_summary="Listar asistencias",
        operation_description="""
        Obtiene una lista paginada de asistencias con filtros opcionales.
        
        **Parámetros de consulta:**
        - `jugador`: ID del jugador para filtrar asistencias
        - `evento`: ID del evento para filtrar asistencias
        - `estado`: Estado de asistencia - `A` (Asiste), `F` (Falta), `J` (Justificado)
        
        **Ejemplos:**
        - `/api/asistencias/?evento=1` - Asistencias de un evento específico
        - `/api/asistencias/?jugador=5&estado=A` - Asistencias confirmadas de un jugador
        """,
        tags=['Asistencias'],
        manual_parameters=[
            openapi.Parameter(
                'jugador',
                openapi.IN_QUERY,
                description="ID del jugador",
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                'evento',
                openapi.IN_QUERY,
                description="ID del evento",
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                'estado',
                openapi.IN_QUERY,
                description="Estado: A (Asiste), F (Falta), J (Justificado)",
                type=openapi.TYPE_STRING,
                enum=['A', 'F', 'J']
            ),
        ],
        responses={
            200: openapi.Response(
                description="Lista de asistencias",
                schema=AsistenciaSerializer(many=True)
            )
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Obtener detalle de una asistencia",
        operation_description="Retorna los detalles completos de una asistencia, incluyendo información del jugador, evento y justificativos.",
        tags=['Asistencias'],
        responses={
            200: openapi.Response(
                description="Detalle de la asistencia",
                schema=AsistenciaSerializer()
            ),
            404: openapi.Response(description="Asistencia no encontrada")
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Registrar una nueva asistencia",
        operation_description="""
        Registra una nueva asistencia de un jugador a un evento.
        
        **Campos requeridos:**
        - `jugador`: ID del jugador
        - `evento`: ID del evento
        
        **Campos opcionales:**
        - `estado`: Estado de asistencia (`A`, `F`, `J`)
        - `motivo`: Motivo de la falta/justificación (si aplica)
        - `observacion`: Observaciones adicionales
        - `justificativo`: Archivo justificativo (para faltas justificadas)
        
        El campo `registrado_por` se asigna automáticamente al usuario autenticado.
        El campo `hora_registro` se establece automáticamente.
        
        **Nota:** No puede haber dos asistencias para el mismo jugador y evento.
        """,
        tags=['Asistencias'],
        request_body=AsistenciaSerializer,
        responses={
            201: openapi.Response(
                description="Asistencia registrada exitosamente",
                schema=AsistenciaSerializer()
            ),
            400: openapi.Response(description="Datos inválidos"),
            409: openapi.Response(description="Ya existe una asistencia para este jugador y evento")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Actualizar una asistencia",
        operation_description="Actualiza los datos de una asistencia existente.",
        tags=['Asistencias'],
        request_body=AsistenciaSerializer,
        responses={
            200: openapi.Response(
                description="Asistencia actualizada",
                schema=AsistenciaSerializer()
            ),
            400: openapi.Response(description="Datos inválidos"),
            404: openapi.Response(description="Asistencia no encontrada")
        }
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Eliminar una asistencia",
        operation_description="Elimina un registro de asistencia del sistema. Esta acción no se puede deshacer.",
        tags=['Asistencias'],
        responses={
            204: openapi.Response(description="Asistencia eliminada"),
            404: openapi.Response(description="Asistencia no encontrada")
        }
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class NominaViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar nóminas de competencias.
    
    Las nóminas son listados versionados de jugadores para campeonatos/competencias.
    Permite control de versiones, activación de nóminas y seguimiento de cambios.
    """
    queryset = Nomina.objects.select_related('categoria', 'creado_por').prefetch_related('detalles__jugador__user')
    serializer_class = NominaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        categoria_id = self.request.query_params.get('categoria')
        estado = self.request.query_params.get('estado')

        if categoria_id:
            queryset = queryset.filter(categoria_id=categoria_id)
        if estado:
            queryset = queryset.filter(estado=estado)

        return queryset

    def perform_create(self, serializer):
        categoria = serializer.validated_data['categoria']
        campeonato = serializer.validated_data.get('campeonato')
        ultima_version = Nomina.objects.filter(
            categoria=categoria,
            campeonato=campeonato
        ).aggregate(version_max=Max('version'))['version_max'] or 0

        nomina = serializer.save(
            creado_por=self.request.user,
            version=ultima_version + 1
        )

        NominaHistorial.objects.create(
            nomina=nomina,
            usuario=self.request.user,
            accion='crear',
            descripcion=f'Se creó la nómina {nomina.nombre}'
        )

    @swagger_auto_schema(
        operation_summary="Listar nóminas",
        operation_description="""
        Obtiene una lista paginada de nóminas con filtros opcionales.
        
        **Parámetros de consulta:**
        - `categoria`: ID de categoría para filtrar nóminas
        - `estado`: Estado de la nómina - `borrador`, `activa`, `archivada`, `cancelada`
        
        **Ejemplos:**
        - `/api/nominas/?estado=activa` - Solo nóminas activas
        - `/api/nominas/?categoria=1&estado=borrador` - Nóminas en borrador de una categoría
        """,
        tags=['Nóminas'],
        manual_parameters=[
            openapi.Parameter(
                'categoria',
                openapi.IN_QUERY,
                description="ID de la categoría",
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                'estado',
                openapi.IN_QUERY,
                description="Estado: borrador, activa, archivada, cancelada",
                type=openapi.TYPE_STRING,
                enum=['borrador', 'activa', 'archivada', 'cancelada']
            ),
        ],
        responses={
            200: openapi.Response(
                description="Lista de nóminas",
                schema=NominaSerializer(many=True)
            )
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Obtener detalle de una nómina",
        operation_description="Retorna los detalles completos de una nómina, incluyendo todos los jugadores (detalles) asociados.",
        tags=['Nóminas'],
        responses={
            200: openapi.Response(
                description="Detalle de la nómina con jugadores",
                schema=NominaSerializer()
            ),
            404: openapi.Response(description="Nómina no encontrada")
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Crear una nueva nómina",
        operation_description="""
        Crea una nueva nómina en el sistema con control automático de versiones.
        
        **Campos requeridos:**
        - `nombre`: Nombre de la nómina (ej: "Nómina Octubre 2024")
        - `categoria`: ID de la categoría
        
        **Campos opcionales:**
        - `campeonato`: Nombre del campeonato/competencia
        - `fecha_competencia`: Fecha de la competencia (formato YYYY-MM-DD)
        - `descripcion`: Descripción adicional
        - `estado`: Estado inicial (default: 'borrador')
        
        **Comportamiento:**
        - La versión se asigna automáticamente incrementando la última versión para la misma categoría y campeonato
        - Se crea un registro en el historial automáticamente
        - El campo `creado_por` se asigna al usuario autenticado
        """,
        tags=['Nóminas'],
        request_body=NominaSerializer,
        responses={
            201: openapi.Response(
                description="Nómina creada exitosamente",
                schema=NominaSerializer()
            ),
            400: openapi.Response(description="Datos inválidos")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Actualizar una nómina",
        operation_description="Actualiza los datos de una nómina existente.",
        tags=['Nóminas'],
        request_body=NominaSerializer,
        responses={
            200: openapi.Response(
                description="Nómina actualizada",
                schema=NominaSerializer()
            ),
            400: openapi.Response(description="Datos inválidos"),
            404: openapi.Response(description="Nómina no encontrada")
        }
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Eliminar una nómina",
        operation_description="Elimina una nómina del sistema. Esta acción no se puede deshacer y eliminará también todos los detalles asociados.",
        tags=['Nóminas'],
        responses={
            204: openapi.Response(description="Nómina eliminada"),
            404: openapi.Response(description="Nómina no encontrada")
        }
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Obtener historial de cambios de una nómina",
        operation_description="""
        Retorna el historial completo de cambios realizados en una nómina.
        
        El historial incluye todas las acciones realizadas: crear, editar, activar,
        agregar jugadores, quitar jugadores, etc., con información del usuario que
        realizó la acción y la fecha.
        
        **Ejemplo de respuesta:**
        ```json
        [
            {
                "id": 1,
                "nomina": 1,
                "usuario": 2,
                "usuario_nombre": "Juan Pérez",
                "accion": "crear",
                "fecha": "2024-11-15T10:30:00Z",
                "descripcion": "Se creó la nómina Nómina Octubre 2024"
            },
            {
                "id": 2,
                "nomina": 1,
                "usuario": 2,
                "usuario_nombre": "Juan Pérez",
                "accion": "agregar_jugador",
                "fecha": "2024-11-15T11:00:00Z",
                "descripcion": "Se agregó al jugador María González a la nómina."
            }
        ]
        ```
        """,
        tags=['Nóminas'],
        responses={
            200: openapi.Response(
                description="Historial de cambios de la nómina",
                schema=NominaHistorialSerializer(many=True)
            ),
            404: openapi.Response(description="Nómina no encontrada")
        }
    )
    @action(detail=True, methods=['get'])
    def historial(self, request, pk=None):
        nomina = self.get_object()
        historial = nomina.historial.select_related('usuario')
        serializer = NominaHistorialSerializer(historial, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_summary="Agregar un jugador a la nómina",
        operation_description="""
        Agrega un jugador a una nómina existente.
        
        **Campos requeridos:**
        - `jugador_id`: ID del jugador a agregar
        
        **Campos opcionales:**
        - `participa_categoria_superior`: Boolean indicando si el jugador participa en categoría superior (default: false)
        
        **Comportamiento:**
        - Si el jugador ya está en la nómina, retorna error 409 (Conflict)
        - Se crea automáticamente un registro en el historial
        - Si no se especifica `participa_categoria_superior`, se determina automáticamente comparando las edades máximas de las categorías
        
        **Ejemplo de request:**
        ```json
        {
            "jugador_id": 5,
            "participa_categoria_superior": false
        }
        ```
        """,
        tags=['Nóminas'],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['jugador_id'],
            properties={
                'jugador_id': openapi.Schema(
                    type=openapi.TYPE_INTEGER,
                    description="ID del jugador a agregar"
                ),
                'participa_categoria_superior': openapi.Schema(
                    type=openapi.TYPE_BOOLEAN,
                    description="Indica si participa en categoría superior",
                    default=False
                )
            }
        ),
        responses={
            201: openapi.Response(
                description="Jugador agregado exitosamente. Retorna la nómina actualizada.",
                schema=NominaSerializer()
            ),
            400: openapi.Response(description="jugador_id es obligatorio"),
            404: openapi.Response(description="Jugador no encontrado"),
            409: openapi.Response(description="El jugador ya está en la nómina")
        }
    )
    @action(detail=True, methods=['post'])
    def agregar_jugador(self, request, pk=None):
        nomina = self.get_object()
        jugador_id = request.data.get('jugador_id')
        participa_superior = request.data.get('participa_categoria_superior')

        if not jugador_id:
            return Response({'detail': 'jugador_id es obligatorio.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            jugador = Jugador.objects.get(pk=jugador_id)
        except Jugador.DoesNotExist:
            return Response({'detail': 'Jugador no encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        participa = False
        if isinstance(participa_superior, bool):
            participa = participa_superior
        elif isinstance(participa_superior, str):
            participa = participa_superior.lower() in ['true', '1', 'yes']
        elif jugador.categoria and nomina.categoria and \
                jugador.categoria.edad_maxima and nomina.categoria.edad_maxima:
            participa = jugador.categoria.edad_maxima < nomina.categoria.edad_maxima
        detalle, created = NominaDetalle.objects.get_or_create(
            nomina=nomina,
            jugador=jugador,
            defaults={'participa_categoria_superior': participa}
        )

        if not created:
            return Response({'detail': 'El jugador ya está en la nómina.'}, status=status.HTTP_409_CONFLICT)

        NominaHistorial.objects.create(
            nomina=nomina,
            usuario=request.user,
            accion='agregar_jugador',
            descripcion=f'Se agregó al jugador {jugador} a la nómina.'
        )

        nomina.refresh_from_db()
        return Response(NominaSerializer(nomina, context={'request': request}).data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_summary="Activar una nómina",
        operation_description="""
        Activa una nómina como versión vigente para su categoría y campeonato.
        
        **Comportamiento:**
        - La nómina especificada se marca como 'activa'
        - Todas las demás nóminas de la misma categoría y campeonato se archivan automáticamente
        - Se crea un registro en el historial de la acción
        - Esta operación es atómica (transacción)
        
        **Nota:** Solo puede haber una nómina activa por categoría y campeonato a la vez.
        
        **Ejemplo de uso:**
        Cuando se necesita activar una nueva versión de nómina, esta acción desactiva
        automáticamente la versión anterior y activa la nueva.
        """,
        tags=['Nóminas'],
        responses={
            200: openapi.Response(
                description="Nómina activada exitosamente. Retorna la nómina actualizada.",
                schema=NominaSerializer()
            ),
            404: openapi.Response(description="Nómina no encontrada")
        }
    )
    @action(detail=True, methods=['post'])
    def activar(self, request, pk=None):
        nomina = self.get_object()

        with transaction.atomic():
            Nomina.objects.filter(
                categoria=nomina.categoria,
                campeonato=nomina.campeonato,
                estado='activa'
            ).exclude(pk=nomina.pk).update(estado='archivada')

            nomina.estado = 'activa'
            nomina.save()

            NominaHistorial.objects.create(
                nomina=nomina,
                usuario=request.user,
                accion='activar',
                descripcion='La nómina fue activada como versión vigente.'
            )

        nomina.refresh_from_db()
        return Response(NominaSerializer(nomina, context={'request': request}).data)


