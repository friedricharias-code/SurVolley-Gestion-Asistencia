from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from core.models import Evento, Jugador, Asistencia, Categoria, Nomina
from django.db.models import Count, Q, Avg
from django.utils import timezone
from datetime import datetime, timedelta
from django.contrib.auth.models import User
from django.http import HttpResponse, JsonResponse
import json
from core.decorators import role_required


@login_required
@role_required('Directiva')
def dashboard_directiva(request):
    """
    Dashboard de directiva con datos reales de la base de datos
    Incluye gráficos de tendencia y métricas por actor
    """
    
    # ===== ESTADÍSTICAS GLOBALES =====
    
    # Total de jugadores registrados
    total_jugadores = Jugador.objects.filter(activo=True).count()
    
    # Total de entrenadores/usuarios (excluyendo superusers)
    total_entrenadores = Evento.objects.values('responsable').distinct().count()
    
    # Total de eventos realizados
    total_eventos = Evento.objects.count()
    
    # Eventos del mes actual
    ahora = timezone.now()
    eventos_mes_actual = Evento.objects.filter(
        fecha__year=ahora.year,
        fecha__month=ahora.month
    ).count()
    
    # Total de nóminas
    total_nominas = Nomina.objects.count()
    nominas_activas = Nomina.objects.filter(estado='activa').count()
    
    # ===== ASISTENCIA GLOBAL =====
    
    # Calcular porcentaje de asistencia
    total_asistencias = Asistencia.objects.count()
    asistencias_presentes = Asistencia.objects.filter(estado='A').count()
    
    if total_asistencias > 0:
        asistencia_global = round((asistencias_presentes / total_asistencias) * 100, 1)
    else:
        asistencia_global = 0
    
    # ===== TENDENCIA MENSUAL (últimos 6 meses) =====
    
    meses_labels = []
    tendencia_asistencia = []
    tendencia_eventos = []
    
    for i in range(5, -1, -1):
        mes_date = ahora - timedelta(days=30*i)
        mes_nombre = mes_date.strftime('%b %Y')
        meses_labels.append(mes_nombre)
        
        # Asistencia del mes
        total_mes = Asistencia.objects.filter(
            evento__fecha__year=mes_date.year,
            evento__fecha__month=mes_date.month
        ).count()
        presentes_mes = Asistencia.objects.filter(
            evento__fecha__year=mes_date.year,
            evento__fecha__month=mes_date.month,
            estado='A'
        ).count()
        
        porcentaje_mes = round((presentes_mes / total_mes * 100), 1) if total_mes > 0 else 0
        tendencia_asistencia.append(porcentaje_mes)
        
        # Eventos del mes
        eventos_del_mes = Evento.objects.filter(
            fecha__year=mes_date.year,
            fecha__month=mes_date.month
        ).count()
        tendencia_eventos.append(eventos_del_mes)
    
    # ===== ASISTENCIA POR CATEGORÍA =====
    
    categorias_asistencia = []
    categorias_nombres = []
    categorias_porcentajes = []
    
    categorias = Categoria.objects.all()
    
    for categoria in categorias:
        jugadores_categoria = Jugador.objects.filter(categoria=categoria, activo=True)
        total_cat = jugadores_categoria.count()
        
        if total_cat > 0:
            # Contar asistencias de esta categoría
            asistencias_cat = Asistencia.objects.filter(
                jugador__categoria=categoria,
                estado='A'
            ).count()
            
            total_asistencias_cat = Asistencia.objects.filter(
                jugador__categoria=categoria
            ).count()
            
            if total_asistencias_cat > 0:
                porcentaje = round((asistencias_cat / total_asistencias_cat) * 100, 1)
            else:
                porcentaje = 0
            
            categorias_asistencia.append({
                'nombre': categoria.nombre,
                'porcentaje': porcentaje,
                'total': total_cat
            })
            categorias_nombres.append(categoria.nombre)
            categorias_porcentajes.append(porcentaje)
    
    # ===== ACTIVIDAD RECIENTE =====
    
    # Últimos eventos
    eventos_recientes = Evento.objects.all().order_by('-fecha', '-hora')[:5]
    
    # ===== RENDIMIENTO POR ENTRENADOR =====
    
    entrenadores_rendimiento = []
    entrenadores_nombres = []
    entrenadores_eventos_count = []
    entrenadores_asistencias = []
    
    entrenadores = User.objects.filter(is_superuser=False, is_staff=False).exclude(username='directiva')
    
    for entrenador in entrenadores:
        # Eventos del entrenador
        eventos_entrenador = Evento.objects.filter(responsable=entrenador)
        total_eventos_ent = eventos_entrenador.count()
        
        if total_eventos_ent > 0:
            # Asistencias en los eventos del entrenador
            asistencias_ent = Asistencia.objects.filter(
                evento__responsable=entrenador,
                estado='A'
            ).count()
            
            total_asistencias_ent = Asistencia.objects.filter(
                evento__responsable=entrenador
            ).count()
            
            if total_asistencias_ent > 0:
                porcentaje_ent = round((asistencias_ent / total_asistencias_ent) * 100, 1)
            else:
                porcentaje_ent = 0
            
            entrenadores_rendimiento.append({
                'nombre': entrenador.get_full_name() or entrenador.username,
                'eventos': total_eventos_ent,
                'asistencia': porcentaje_ent,
                'entrenador_id': entrenador.id
            })
            
            entrenadores_nombres.append(entrenador.get_full_name() or entrenador.username)
            entrenadores_eventos_count.append(total_eventos_ent)
            entrenadores_asistencias.append(porcentaje_ent)
    
    # ===== ACCESOS RÁPIDOS =====
    
    # Próximos eventos
    proximos_eventos = Evento.objects.filter(fecha__gte=ahora.date()).order_by('fecha', 'hora')[:3]
    
    # Nóminas recientes
    nominas_recientes = Nomina.objects.all().order_by('-fecha_creacion')[:3]
    
    context = {
        # Estadísticas generales
        'asistencia_global': asistencia_global,
        'total_jugadores': total_jugadores,
        'total_entrenadores': total_entrenadores,
        'total_eventos': total_eventos,
        'eventos_mes_actual': eventos_mes_actual,
        'total_nominas': total_nominas,
        'nominas_activas': nominas_activas,
        
        # Tendencia mensual (para gráficos)
        'meses_labels': json.dumps(meses_labels),
        'tendencia_asistencia': json.dumps(tendencia_asistencia),
        'tendencia_eventos': json.dumps(tendencia_eventos),
        
        # Por categoría
        'categorias_asistencia': categorias_asistencia,
        'categorias_nombres': json.dumps(categorias_nombres),
        'categorias_porcentajes': json.dumps(categorias_porcentajes),
        
        # Rendimiento por entrenador
        'entrenadores_rendimiento': entrenadores_rendimiento,
        'entrenadores_nombres': json.dumps(entrenadores_nombres),
        'entrenadores_eventos': json.dumps(entrenadores_eventos_count),
        'entrenadores_asistencias': json.dumps(entrenadores_asistencias),
        
        # Actividad
        'eventos_recientes': eventos_recientes,
        'proximos_eventos': proximos_eventos,
        'nominas_recientes': nominas_recientes,
    }
    
    return render(request, 'directiva/dashboard.html', context)


# ==================== VISTAS DE LISTAS ====================

@login_required
@role_required('Directiva')
def lista_jugadores(request):
    """Lista completa de jugadores con filtros"""
    jugadores = Jugador.objects.filter(activo=True).select_related('user', 'categoria').order_by('categoria', 'numero')
    
    # Filtrar por categoría si se especifica
    categoria_id = request.GET.get('categoria')
    if categoria_id:
        jugadores = jugadores.filter(categoria_id=categoria_id)
    
    categorias = Categoria.objects.all()
    
    context = {
        'jugadores': jugadores,
        'categorias': categorias,
        'categoria_filtro': categoria_id,
    }
    return render(request, 'directiva/lista_jugadores.html', context)


@login_required
@role_required('Directiva')
def lista_eventos(request):
    """Lista completa de eventos con filtros"""
    eventos = Evento.objects.all().select_related('categoria', 'responsable').order_by('-fecha', '-hora')
    
    # Filtrar por categoría
    categoria_id = request.GET.get('categoria')
    if categoria_id:
        eventos = eventos.filter(categoria_id=categoria_id)
    
    # Filtrar por tipo
    tipo = request.GET.get('tipo')
    if tipo:
        eventos = eventos.filter(tipo=tipo)
    
    categorias = Categoria.objects.all()
    
    context = {
        'eventos': eventos,
        'categorias': categorias,
        'tipos': Evento.TIPO_CHOICES,
        'categoria_filtro': categoria_id,
        'tipo_filtro': tipo,
    }
    return render(request, 'directiva/lista_eventos.html', context)


@login_required
@role_required('Directiva')
def lista_nominas(request):
    """Lista completa de nóminas con filtros"""
    nominas = Nomina.objects.all().select_related('categoria', 'creado_por').order_by('-fecha_creacion')
    
    # Filtrar por categoría
    categoria_id = request.GET.get('categoria')
    if categoria_id:
        nominas = nominas.filter(categoria_id=categoria_id)
    
    # Filtrar por estado
    estado = request.GET.get('estado')
    if estado:
        nominas = nominas.filter(estado=estado)
    
    categorias = Categoria.objects.all()
    
    context = {
        'nominas': nominas,
        'categorias': categorias,
        'estados': Nomina.ESTADO_CHOICES,
        'categoria_filtro': categoria_id,
        'estado_filtro': estado,
    }
    return render(request, 'directiva/lista_nominas.html', context)


@login_required
@role_required('Directiva')
def lista_asistencias(request):
    """Lista completa de asistencias con filtros"""
    asistencias = Asistencia.objects.all().select_related('jugador__user', 'evento', 'jugador__categoria').order_by('-evento__fecha')
    
    # Filtrar por evento
    evento_id = request.GET.get('evento')
    if evento_id:
        asistencias = asistencias.filter(evento_id=evento_id)
    
    # Filtrar por estado
    estado = request.GET.get('estado')
    if estado:
        asistencias = asistencias.filter(estado=estado)
    
    eventos = Evento.objects.all().order_by('-fecha')[:20]  # Últimos 20 eventos
    
    context = {
        'asistencias': asistencias,
        'eventos': eventos,
        'estados': Asistencia.ESTADO_CHOICES,
        'evento_filtro': evento_id,
        'estado_filtro': estado,
    }
    return render(request, 'directiva/lista_asistencias.html', context)


# ==================== EXPORTACIONES PDF ====================

@login_required
@role_required('Directiva')
def exportar_jugadores_pdf(request):
    """Exportar lista de jugadores a PDF"""
    from io import BytesIO
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib import colors
    
    categoria_id = request.GET.get('categoria')
    
    jugadores = Jugador.objects.filter(activo=True).select_related('user', 'categoria').order_by('categoria', 'numero')
    if categoria_id:
        jugadores = jugadores.filter(categoria_id=categoria_id)
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()
    
    # Título
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1e3a8a'),
        spaceAfter=20,
        alignment=1
    )
    
    titulo = "LISTA DE JUGADORES"
    if categoria_id:
        cat = Categoria.objects.get(pk=categoria_id)
        titulo += f" - {cat.nombre}"
    
    elements.append(Paragraph(titulo, title_style))
    elements.append(Paragraph(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 0.3*inch))
    
    # Tabla de jugadores
    data = [['#', 'Nombre Completo', 'RUT', 'Categoría', 'Teléfono', 'Fecha Nacimiento']]
    for jugador in jugadores:
        data.append([
            str(jugador.numero),
            jugador.user.get_full_name(),
            jugador.rut or 'N/A',
            str(jugador.categoria),
            jugador.telefono or 'N/A',
            jugador.fecha_nacimiento.strftime('%d/%m/%Y') if jugador.fecha_nacimiento else 'N/A'
        ])
    
    table = Table(data, colWidths=[0.5*inch, 2.5*inch, 1.2*inch, 1.5*inch, 1.2*inch, 1.2*inch])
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
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="jugadores_{datetime.now().strftime("%Y%m%d")}.pdf"'
    return response


@login_required
@role_required('Directiva')
def exportar_eventos_pdf(request):
    """Exportar lista de eventos a PDF"""
    from io import BytesIO
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib import colors
    
    categoria_id = request.GET.get('categoria')
    tipo = request.GET.get('tipo')
    
    eventos = Evento.objects.all().select_related('categoria', 'responsable').order_by('-fecha', '-hora')
    if categoria_id:
        eventos = eventos.filter(categoria_id=categoria_id)
    if tipo:
        eventos = eventos.filter(tipo=tipo)
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()
    
    # Título
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1e3a8a'),
        spaceAfter=20,
        alignment=1
    )
    
    elements.append(Paragraph("LISTA DE EVENTOS", title_style))
    elements.append(Paragraph(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 0.3*inch))
    
    # Tabla de eventos
    data = [['Nombre', 'Tipo', 'Categoría', 'Fecha', 'Hora', 'Ubicación', 'Responsable']]
    for evento in eventos:
        data.append([
            evento.nombre,
            evento.get_tipo_display(),
            str(evento.categoria),
            evento.fecha.strftime('%d/%m/%Y'),
            evento.hora.strftime('%H:%M'),
            evento.ubicacion,
            evento.responsable.get_full_name() if evento.responsable else 'N/A'
        ])
    
    table = Table(data, colWidths=[1.8*inch, 1*inch, 1*inch, 1*inch, 0.8*inch, 1.5*inch, 1.5*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(table)
    
    doc.build(elements)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="eventos_{datetime.now().strftime("%Y%m%d")}.pdf"'
    return response


@login_required
@role_required('Directiva')
def exportar_asistencias_pdf(request):
    """Exportar lista de asistencias a PDF"""
    from io import BytesIO
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib import colors
    
    evento_id = request.GET.get('evento')
    estado = request.GET.get('estado')
    
    asistencias = Asistencia.objects.all().select_related('jugador__user', 'evento', 'jugador__categoria').order_by('-evento__fecha')
    if evento_id:
        asistencias = asistencias.filter(evento_id=evento_id)
    if estado:
        asistencias = asistencias.filter(estado=estado)
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()
    
    # Título
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1e3a8a'),
        spaceAfter=20,
        alignment=1
    )
    
    elements.append(Paragraph("REGISTRO DE ASISTENCIAS", title_style))
    elements.append(Paragraph(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 0.3*inch))
    
    # Tabla de asistencias
    data = [['Jugador', 'Categoría', 'Evento', 'Fecha', 'Estado', 'Motivo']]
    for asistencia in asistencias:
        data.append([
            asistencia.jugador.user.get_full_name(),
            str(asistencia.jugador.categoria),
            asistencia.evento.nombre,
            asistencia.evento.fecha.strftime('%d/%m/%Y'),
            asistencia.get_estado_display() if asistencia.estado else 'Sin marcar',
            asistencia.get_motivo_display() if asistencia.motivo else '-'
        ])
    
    table = Table(data, colWidths=[2*inch, 1.2*inch, 2*inch, 1*inch, 1*inch, 1.5*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(table)
    
    doc.build(elements)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="asistencias_{datetime.now().strftime("%Y%m%d")}.pdf"'
    return response


@login_required
@role_required('Directiva')
def exportar_nominas_pdf(request):
    """Exportar lista de nóminas a PDF"""
    from io import BytesIO
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib import colors
    
    categoria_id = request.GET.get('categoria')
    estado = request.GET.get('estado')
    
    nominas = Nomina.objects.all().select_related('categoria', 'creado_por').order_by('-fecha_creacion')
    if categoria_id:
        nominas = nominas.filter(categoria_id=categoria_id)
    if estado:
        nominas = nominas.filter(estado=estado)
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()
    
    # Título
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1e3a8a'),
        spaceAfter=20,
        alignment=1
    )
    
    elements.append(Paragraph("LISTA DE NÓMINAS", title_style))
    elements.append(Paragraph(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 0.3*inch))
    
    # Tabla de nóminas
    data = [['Nombre', 'Categoría', 'Campeonato', 'Estado', 'Total Jugadores', 'Fecha Creación', 'Creado Por']]
    for nomina in nominas:
        data.append([
            nomina.nombre,
            str(nomina.categoria),
            nomina.campeonato or 'N/A',
            nomina.get_estado_display(),
            str(nomina.total_jugadores),
            nomina.fecha_creacion.strftime('%d/%m/%Y'),
            nomina.creado_por.get_full_name() if nomina.creado_por else 'N/A'
        ])
    
    table = Table(data, colWidths=[2*inch, 1.2*inch, 1.5*inch, 1*inch, 1*inch, 1*inch, 1.5*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(table)
    
    doc.build(elements)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="nominas_{datetime.now().strftime("%Y%m%d")}.pdf"'
    return response


@login_required
@role_required('Directiva')
def exportar_certificado_asistencia(request, jugador_id):
    """Generar certificado de asistencia para un jugador"""
    from io import BytesIO
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    
    jugador = get_object_or_404(Jugador, pk=jugador_id)
    
    # Calcular estadísticas de asistencia del jugador
    total_eventos = Asistencia.objects.filter(jugador=jugador).count()
    asistencias = Asistencia.objects.filter(jugador=jugador, estado='A').count()
    porcentaje = round((asistencias / total_eventos * 100), 1) if total_eventos > 0 else 0
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # Estilo personalizado para el título
    title_style = ParagraphStyle(
        'CertificateTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1e3a8a'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    # Estilo para el cuerpo
    body_style = ParagraphStyle(
        'CertificateBody',
        parent=styles['Normal'],
        fontSize=12,
        alignment=TA_JUSTIFY,
        spaceAfter=20,
        leading=18
    )
    
    # Estilo para datos destacados
    highlight_style = ParagraphStyle(
        'Highlight',
        parent=styles['Normal'],
        fontSize=14,
        textColor=colors.HexColor('#1e3a8a'),
        alignment=TA_CENTER,
        spaceAfter=15,
        fontName='Helvetica-Bold'
    )
    
    # Contenido del certificado
    elements.append(Spacer(1, 0.5*inch))
    elements.append(Paragraph("CERTIFICADO DE ASISTENCIA", title_style))
    elements.append(Spacer(1, 0.3*inch))
    
    texto_certificado = f"""
    La Directiva de <b>SurVolley</b> certifica que <b>{jugador.user.get_full_name()}</b>, 
    RUT {jugador.rut or 'N/A'}, perteneciente a la categoría <b>{jugador.categoria}</b>, 
    ha participado en las actividades deportivas de la institución.
    """
    elements.append(Paragraph(texto_certificado, body_style))
    elements.append(Spacer(1, 0.3*inch))
    
    # Estadísticas
    elements.append(Paragraph(f"Total de Eventos: {total_eventos}", highlight_style))
    elements.append(Paragraph(f"Asistencias Registradas: {asistencias}", highlight_style))
    elements.append(Paragraph(f"Porcentaje de Asistencia: {porcentaje}%", highlight_style))
    
    elements.append(Spacer(1, 0.5*inch))
    
    footer_text = f"""
    Este certificado se expide a solicitud del interesado para los fines que estime conveniente.
    <br/><br/>
    Fecha de emisión: {datetime.now().strftime('%d de %B de %Y')}
    <br/><br/>
    <b>SurVolley - Club de Voleibol</b>
    """
    elements.append(Paragraph(footer_text, body_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="certificado_{jugador.user.username}_{datetime.now().strftime("%Y%m%d")}.pdf"'
    return response


# ==================== EXPORTACIONES EXCEL ====================

@login_required
@role_required('Directiva')
def exportar_jugadores_excel(request):
    """Exportar lista de jugadores a Excel"""
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill
    from io import BytesIO
    
    categoria_id = request.GET.get('categoria')
    
    jugadores = Jugador.objects.filter(activo=True).select_related('user', 'categoria').order_by('categoria', 'numero')
    if categoria_id:
        jugadores = jugadores.filter(categoria_id=categoria_id)
    
    # Crear workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Jugadores"
    
    # Estilos
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1e3a8a", end_color="1e3a8a", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    
    # Encabezados
    headers = ['#', 'Nombre Completo', 'RUT', 'Categoría', 'Teléfono', 'Email', 'Fecha Nacimiento']
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
    
    # Datos
    for row, jugador in enumerate(jugadores, start=2):
        ws.cell(row=row, column=1, value=jugador.numero)
        ws.cell(row=row, column=2, value=jugador.user.get_full_name())
        ws.cell(row=row, column=3, value=jugador.rut or 'N/A')
        ws.cell(row=row, column=4, value=str(jugador.categoria))
        ws.cell(row=row, column=5, value=jugador.telefono or 'N/A')
        ws.cell(row=row, column=6, value=jugador.user.email)
        ws.cell(row=row, column=7, value=jugador.fecha_nacimiento.strftime('%d/%m/%Y') if jugador.fecha_nacimiento else 'N/A')
    
    # Ajustar anchos de columna
    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 30
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 20
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 30
    ws.column_dimensions['G'].width = 18
    
    # Guardar en buffer
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="jugadores_{datetime.now().strftime("%Y%m%d")}.xlsx"'
    return response


@login_required
@role_required('Directiva')
def exportar_asistencias_excel(request):
    """Exportar lista de asistencias a Excel"""
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill
    from io import BytesIO
    
    evento_id = request.GET.get('evento')
    estado = request.GET.get('estado')
    
    asistencias = Asistencia.objects.all().select_related('jugador__user', 'evento', 'jugador__categoria').order_by('-evento__fecha')
    if evento_id:
        asistencias = asistencias.filter(evento_id=evento_id)
    if estado:
        asistencias = asistencias.filter(estado=estado)
    
    # Crear workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Asistencias"
    
    # Estilos
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1e3a8a", end_color="1e3a8a", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    
    # Encabezados
    headers = ['Jugador', 'Categoría', 'Evento', 'Fecha', 'Estado', 'Motivo', 'Observación']
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
    
    # Datos
    for row, asistencia in enumerate(asistencias, start=2):
        ws.cell(row=row, column=1, value=asistencia.jugador.user.get_full_name())
        ws.cell(row=row, column=2, value=str(asistencia.jugador.categoria))
        ws.cell(row=row, column=3, value=asistencia.evento.nombre)
        ws.cell(row=row, column=4, value=asistencia.evento.fecha.strftime('%d/%m/%Y'))
        ws.cell(row=row, column=5, value=asistencia.get_estado_display() if asistencia.estado else 'Sin marcar')
        ws.cell(row=row, column=6, value=asistencia.get_motivo_display() if asistencia.motivo else '-')
        ws.cell(row=row, column=7, value=asistencia.observacion or '-')
    
    # Ajustar anchos de columna
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 30
    ws.column_dimensions['D'].width = 15
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 20
    ws.column_dimensions['G'].width = 40
    
    # Guardar en buffer
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="asistencias_{datetime.now().strftime("%Y%m%d")}.xlsx"'
    return response
