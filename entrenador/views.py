from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView
from django.utils.decorators import method_decorator
from django.contrib import messages
from django.db.models import Count, Q
from django.utils import timezone
from datetime import datetime, timedelta
from core.models import Evento, Jugador, Asistencia, Categoria, Nomina, NominaDetalle, NominaHistorial  # ← Agregar estos
from core.forms import EventoForm, NominaForm, AgregarJugadorNominaForm  # ← Y estos
from django.urls import reverse
from django.http import JsonResponse
import json
from django.db import models
from core.decorators import role_required


@login_required
@role_required('Entrenador')
def dashboard_entrenador(request):
    """
    Dashboard del entrenador con datos reales de la base de datos
    """
    # Total de jugadores activos
    jugadores_activos = Jugador.objects.filter(activo=True).count()
    
    # Eventos realizados (pasados)
    eventos_realizados = Evento.objects.filter(fecha__lt=timezone.now().date()).count()
    
    # Justificados pendientes
    justificados = Asistencia.objects.filter(estado='J').count()
    
    # Calcular asistencia promedio GENERAL
    total_asistencias = Asistencia.objects.count()
    asistencias_presentes = Asistencia.objects.filter(estado='A').count()
    asistencia_promedio = round((asistencias_presentes / total_asistencias * 100), 1) if total_asistencias > 0 else 0
    
    # Asistencia por categoría
    categorias = Categoria.objects.all()
    categorias_nombres = []
    asistencia_por_categoria = []
    
    for categoria in categorias:
        jugadores_categoria = Jugador.objects.filter(categoria=categoria)
        total = Asistencia.objects.filter(jugador__in=jugadores_categoria).count()
        presentes = Asistencia.objects.filter(jugador__in=jugadores_categoria, estado='A').count()
        porcentaje = round((presentes / total * 100), 1) if total > 0 else 0
        
        categorias_nombres.append(categoria.nombre)
        asistencia_por_categoria.append(porcentaje)
    
    # Tendencia semanal (últimas 7 semanas)
    tendencia_semanal = []
    for i in range(6, -1, -1):
        semana_inicio = datetime.now().date() - timedelta(days=7*(i+1))
        semana_fin = datetime.now().date() - timedelta(days=7*i)
        
        total_semana = Asistencia.objects.filter(
            evento__fecha__gte=semana_inicio,
            evento__fecha__lt=semana_fin
        ).count()
        presentes_semana = Asistencia.objects.filter(
            evento__fecha__gte=semana_inicio,
            evento__fecha__lt=semana_fin,
            estado='A'
        ).count()
        
        porcentaje_semana = round((presentes_semana / total_semana * 100), 1) if total_semana > 0 else 0
        tendencia_semanal.append(porcentaje_semana)
    
    # Próximo evento
    proximo_evento = Evento.objects.filter(
        fecha__gte=timezone.now().date()
    ).order_by('fecha', 'hora').first()
    
    # Última asistencia registrada (evento MÁS RECIENTE con asistencias)
    ultimo_evento_con_asistencia = Evento.objects.filter(
        asistencias__isnull=False
    ).distinct().order_by('-fecha', '-hora').first()
    
    ultima_asistencia_data = None
    if ultimo_evento_con_asistencia:
        asistencias_evento = Asistencia.objects.filter(evento=ultimo_evento_con_asistencia)
        total = asistencias_evento.count()
        presentes = asistencias_evento.filter(estado='A').count()
        porcentaje = round((presentes / total * 100), 1) if total > 0 else 0
        
        ultima_asistencia_data = {
            'porcentaje': porcentaje,
            'presentes': presentes,
            'total': total,
            'evento': ultimo_evento_con_asistencia
        }
    
    # Eventos próximos (para la lista en el dashboard)
    eventos_proximos = Evento.objects.filter(
        fecha__gte=timezone.now().date()
    ).order_by('fecha', 'hora')[:3]
    
    # Faltas recientes sin justificar
    faltas_recientes = Asistencia.objects.filter(
        estado='F',
        justificativo=''
    ).select_related('jugador__user', 'evento').order_by('-id')[:5]
    
    context = {
        'asistencia_promedio': int(asistencia_promedio),
        'eventos_realizados': eventos_realizados,
        'jugadores_activos': jugadores_activos,
        'justificados': justificados,
        'categorias': categorias_nombres,
        'asistencia_por_categoria': asistencia_por_categoria,
        'tendencia_semanal': tendencia_semanal,
        'proximo_evento': proximo_evento,
        'ultima_asistencia': ultima_asistencia_data,
        'eventos_proximos': eventos_proximos,
        'faltas_recientes': faltas_recientes,
    }
    
    return render(request, 'entrenador/dashboard.html', context)


@login_required
@role_required('Entrenador')
def checkin_evento(request, evento_id=None):
    """
    Vista para check-in de asistencia.
    Si no se proporciona evento_id, redirige al evento más reciente.
    Si no hay eventos, muestra un mensaje amigable.
    """
    # Si no se proporciona evento_id, buscar el evento más reciente
    if evento_id is None:
        evento = Evento.objects.order_by('-fecha', '-hora').first()
        if not evento:
            # No hay eventos en la base de datos
            messages.warning(request, 'No hay eventos disponibles. Por favor, crea un evento primero.')
            return redirect('entrenador:eventos_list')
        # Redirigir al evento más reciente usando URL directa
        return redirect(f'/entrenador/checkin/{evento.id}/')
    
    # Intentar obtener el evento, si no existe mostrar mensaje amigable
    try:
        evento = Evento.objects.get(pk=evento_id)
    except Evento.DoesNotExist:
        messages.error(request, f'No se encontró el evento con ID {evento_id}. Por favor, selecciona un evento válido.')
        return redirect('entrenador:eventos_list')
    
    # Obtener jugadores de la categoría del evento
    jugadores_categoria = Jugador.objects.filter(categoria=evento.categoria)

    if evento.nomina:
        jugadores_categoria = [detalle.jugador for detalle in evento.nomina.detalles.all()]
    else:
        jugadores_categoria = Jugador.objects.filter(categoria=evento.categoria, activo=True)
    
    if not jugadores_categoria:
        messages.info(request, f'No hay jugadores registrados en la categoría "{evento.categoria}". Por favor, registra jugadores primero.')
    
    # Crear lista de jugadores con sus asistencias
    jugadores_con_asistencia = []
    for jugador in jugadores_categoria:
        asistencia, created = Asistencia.objects.get_or_create(
            jugador=jugador,
            evento=evento,
            defaults={'registrado_por': request.user}
        )
        jugador.asistencia = asistencia
        jugadores_con_asistencia.append(jugador)
    
    if request.method == 'POST':
        contador = 0
        for jugador in jugadores_con_asistencia:
            estado = request.POST.get(f'estado_{jugador.id}')
            if estado == '' or estado == 'None':
                estado = None  # Esto sí es válido

            if estado:  # Solo procesar si se marcó un estado
                asistencia = jugador.asistencia
                asistencia.estado = estado
                asistencia.registrado_por = request.user
                
                # Procesar justificación solo si el estado es 'J'
                if estado == 'J':
                    asistencia.motivo = request.POST.get(f'motivo_{jugador.id}', '')
                    asistencia.observacion = request.POST.get(f'observacion_{jugador.id}', '')
                    justificativo = request.FILES.get(f'justificativo_{jugador.id}')
                    if justificativo:
                        asistencia.justificativo = justificativo
                else:
                    # Limpiar campos de justificación si no está justificado
                    asistencia.motivo = ''
                    asistencia.observacion = ''
                
                asistencia.save()
                contador += 1
        
        if contador > 0:
            messages.success(request, f'Asistencia del evento "{evento.nombre}" guardada correctamente ({contador} jugadores procesados).')
        else:
            messages.warning(request, 'No se registraron cambios en la asistencia.')
        
        return redirect('entrenador:checkin_evento_con_id', evento_id=evento.id)
    
    context = {
        'evento': evento,
        'jugadores': jugadores_con_asistencia,
    }
    
    return render(request, 'entrenador/checkin.html', context)


@method_decorator(login_required, name='dispatch')
@method_decorator(role_required('Entrenador'), name='dispatch')
class EventosListView(ListView):
    model = Evento
    template_name = 'entrenador/eventos.html'
    context_object_name = 'eventos'
    paginate_by = 10
    
    def get_queryset(self):
        # El entrenador puede ver todos los eventos o filtrar por sus categorías
        return Evento.objects.all().select_related('categoria', 'responsable').order_by('-fecha', '-hora')


@login_required
@role_required('Entrenador')
def evento_crear(request):
    """
    Vista para crear un nuevo evento
    """
    if request.method == 'POST':
        form = EventoForm(request.POST)
        if form.is_valid():
            evento = form.save(commit=False)
            evento.creado_por = request.user
            if not evento.responsable:
                evento.responsable = request.user
            evento.save()
            messages.success(request, f'Evento "{evento.nombre}" creado exitosamente.')
            return redirect('entrenador:eventos_list')
    else:
        form = EventoForm()
    
    return render(request, 'entrenador/evento_form.html', {
        'form': form,
        'titulo': 'Crear Evento',
        'boton': 'Crear Evento'
    })


@login_required
@role_required('Entrenador')
def evento_detalle(request, evento_id):
    """
    Vista para ver detalles de un evento y sus asistencias
    """
    evento = get_object_or_404(Evento, pk=evento_id)
    asistencias = evento.asistencias.select_related('jugador__user').all()
    
    # Calcular estadísticas
    total_jugadores = asistencias.count()
    presentes = asistencias.filter(estado='A').count()
    ausentes = asistencias.filter(estado='F').count()
    justificados = asistencias.filter(estado='J').count()
    sin_marcar = asistencias.filter(Q(estado__isnull=True) | Q(estado='')).count()
    porcentaje_asistencia = (presentes / total_jugadores * 100) if total_jugadores > 0 else 0
    
    return render(request, 'entrenador/evento_detalle.html', {
        'evento': evento,
        'asistencias': asistencias,
        'total_jugadores': total_jugadores,
        'presentes': presentes,
        'ausentes': ausentes,
        'justificados': justificados,
        'sin_marcar': sin_marcar,
        'porcentaje_asistencia': round(porcentaje_asistencia, 1)
    })


@login_required
@role_required('Entrenador')
def evento_editar(request, evento_id):
    """
    Vista para editar un evento existente
    """
    evento = get_object_or_404(Evento, pk=evento_id)
    
    if request.method == 'POST':
        form = EventoForm(request.POST, instance=evento)
        if form.is_valid():
            form.save()
            messages.success(request, f'Evento "{evento.nombre}" actualizado exitosamente.')
            return redirect('entrenador:eventos_list')
    else:
        form = EventoForm(instance=evento)
    
    return render(request, 'entrenador/evento_form.html', {
        'form': form,
        'evento': evento,
        'titulo': 'Editar Evento',
        'boton': 'Guardar Cambios'
    })


@login_required
@role_required('Entrenador')
def evento_eliminar(request, evento_id):
    """
    Vista para eliminar un evento
    """
    evento = get_object_or_404(Evento, pk=evento_id)
    
    if request.method == 'POST':
        nombre_evento = evento.nombre
        evento.delete()
        messages.success(request, f'Evento "{nombre_evento}" eliminado exitosamente.')
        return redirect('entrenador:eventos_list')
    
    return render(request, 'entrenador/evento_confirmar_eliminar.html', {'evento': evento})


@method_decorator(login_required, name='dispatch')
@method_decorator(role_required('Entrenador'), name='dispatch')
class NominasListView(ListView):
    model = Nomina
    template_name = 'entrenador/nominas_list.html'
    context_object_name = 'nominas'
    paginate_by = 10
    
    def get_queryset(self):
        # Obtener todas las nóminas sin filtrar por jugadores
        queryset = Nomina.objects.select_related('categoria', 'creado_por')
        
        # Filtrar por categoría si se envía parámetro
        categoria_id = self.request.GET.get('categoria')
        if categoria_id:
            queryset = queryset.filter(categoria_id=categoria_id)
        
        return queryset.order_by('-fecha_creacion')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categorias'] = Categoria.objects.all()
        context['categoria_filtro'] = self.request.GET.get('categoria', '')
        return context

# ============================================
# VISTAS PARA NÓMINAS (HU04)
# ============================================

@login_required
@role_required('Entrenador')
def nomina_crear(request):
    """Crear una nueva nómina"""
    if request.method == 'POST':
        form = NominaForm(request.POST)
        if form.is_valid():
            nomina = form.save(commit=False)
            nomina.creado_por = request.user
            
            # Verificar si existe una versión anterior
            ultima_version = Nomina.objects.filter(
                categoria=nomina.categoria,
                campeonato=nomina.campeonato
            ).aggregate(models.Max('version'))['version__max'] or 0
            
            nomina.version = ultima_version + 1
            nomina.save()
            
            # Registrar en historial
            NominaHistorial.objects.create(
                nomina=nomina,
                usuario=request.user,
                accion='crear',
                descripcion=f'Nómina creada: {nomina.nombre}'
            )
            
            messages.success(request, f'Nómina "{nomina.nombre}" creada exitosamente.')
            return redirect('entrenador:nomina_detalle', nomina_id=nomina.id)
    else:
        form = NominaForm()
    
    return render(request, 'entrenador/nomina_form.html', {
        'form': form,
        'titulo': 'Crear Nueva Nómina',
        'boton': 'Crear Nómina'
    })


@login_required
@role_required('Entrenador')
def nomina_detalle(request, nomina_id):
    """Ver detalle de una nómina y agregar/quitar jugadores"""
    nomina = get_object_or_404(Nomina, pk=nomina_id)
    detalles = nomina.detalles.select_related('jugador__user').all()
    
    # Calcular estadísticas
    total_jugadores = nomina.total_jugadores
    en_categoria_regular = nomina.detalles.filter(participa_categoria_superior=False).count()
    en_categoria_superior = nomina.detalles.filter(participa_categoria_superior=True).count()
    
    # Jugadores disponibles para agregar (de la misma categoría)
    cat_superior = nomina.categoria
    cats_inferiores = Categoria.objects.filter(edad_maxima__lte=cat_superior.edad_maxima)

    jugadores_disponibles = Jugador.objects.filter(
        categoria__in=cats_inferiores,
        activo=True
    ).exclude(
        id__in=nomina.detalles.values_list('jugador_id', flat=True)
    ).order_by('categoria__edad_maxima', 'numero')

    return render(request, 'entrenador/nomina_detalle.html', {
        'nomina': nomina,
        'detalles': detalles,
        'total_jugadores': total_jugadores,
        'en_categoria_regular': en_categoria_regular,
        'en_categoria_superior': en_categoria_superior,
        'jugadores_disponibles': jugadores_disponibles,
    })

@login_required
@role_required('Entrenador')
def nomina_agregar_jugador(request, nomina_id):
    """Agregar varios jugadores a la nómina y detectar si son de categoría inferior"""
    nomina = get_object_or_404(Nomina, pk=nomina_id)
    if request.method == 'POST':
        jugadores_ids = request.POST.getlist('jugadores')
        count = 0
        for jugador_id in jugadores_ids:
            jugador = Jugador.objects.get(id=jugador_id)
            # Si la edad máxima del jugador es menor a la de la nómina => Es de categoría inferior
            cat_jugador = jugador.categoria
            cat_nomina = nomina.categoria
            es_inferior = cat_jugador.edad_maxima < cat_nomina.edad_maxima
            detalle, created = NominaDetalle.objects.get_or_create(
                nomina=nomina,
                jugador=jugador,
                defaults={'participa_categoria_superior': es_inferior}
            )
            if created:
                count += 1
        messages.success(request, f'Se agregaron {count} jugadores a la nómina.')
        return redirect('entrenador:nomina_detalle', nomina_id=nomina.id)
    return redirect('entrenador:nomina_detalle', nomina_id=nomina.id)

@login_required
@role_required('Entrenador')
def nomina_quitar_jugador(request, detalle_id):
    """Quitar un jugador de la nómina"""
    detalle = get_object_or_404(NominaDetalle, pk=detalle_id)
    nomina = detalle.nomina
    jugador = detalle.jugador
    
    detalle.delete()
    
    # Registrar en historial
    NominaHistorial.objects.create(
        nomina=nomina,
        usuario=request.user,
        accion='quitar_jugador',
        descripcion=f'Jugador {jugador} removido de la nómina'
    )
    
    messages.success(request, f'{jugador.user.get_full_name()} fue removido de la nómina.')
    return redirect('entrenador:nomina_detalle', nomina_id=nomina.id)


@login_required
@role_required('Entrenador')
def nomina_activar(request, nomina_id):
    """Activar una nómina como versión actual"""
    nomina = get_object_or_404(Nomina, pk=nomina_id)
    
    # Desactivar versiones anteriores
    Nomina.objects.filter(
        categoria=nomina.categoria,
        campeonato=nomina.campeonato,
        estado='activa'
    ).update(estado='archivada')
    
    nomina.estado = 'activa'
    nomina.save()
    
    NominaHistorial.objects.create(
        nomina=nomina,
        usuario=request.user,
        accion='activar',
        descripcion='Nómina activada como versión actual'
    )
    
    messages.success(request, 'Nómina activada exitosamente.')
    return redirect('entrenador:nomina_detalle', nomina_id=nomina.id)


@login_required
@role_required('Entrenador')
def nomina_historial(request, nomina_id):
    """Ver el historial de cambios de una nómina"""
    nomina = get_object_or_404(Nomina, pk=nomina_id)
    historial = nomina.historial.all()
    
    return render(request, 'entrenador/nomina_historial.html', {
        'nomina': nomina,
        'historial': historial,
    })


@login_required
@role_required('Entrenador')
def nomina_exportar_pdf(request, nomina_id):
    """Exportar nómina a PDF"""
    nomina = get_object_or_404(Nomina, pk=nomina_id)
    detalles = nomina.detalles.select_related('jugador__user')
    
    from django.http import FileResponse
    from io import BytesIO
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib import colors
    
    # Crear PDF en memoria
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # Título
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#1e3a8a'),
        spaceAfter=20,
        alignment=1
    )
    
    elements.append(Paragraph(f"NÓMINA: {nomina.nombre}", title_style))
    elements.append(Paragraph(f"Categoría: {nomina.categoria}", styles['Normal']))
    if nomina.campeonato:
        elements.append(Paragraph(f"Campeonato: {nomina.campeonato}", styles['Normal']))
    elements.append(Spacer(1, 0.3*inch))
    
    # Tabla de jugadores
    data = [['Nombre', 'Categoría', 'De Categoría Inferior']]
    for detalle in detalles:
        participacion = "Si" if detalle.participa_categoria_superior else "No"
        data.append([
            detalle.jugador.user.get_full_name(),
            str(detalle.jugador.categoria),
            participacion
        ])
    
    table = Table(data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(table)
    
    doc.build(elements)
    buffer.seek(0)
    
    response = FileResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="nomina_{nomina.id}.pdf"'
    return response
