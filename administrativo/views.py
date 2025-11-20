from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView
from django.utils.decorators import method_decorator
from django.utils import timezone
from django.db.models import Count, Q, Avg
from django.http import HttpResponse
from datetime import datetime, timedelta, date
from core.models import Evento, Categoria, Jugador, Asistencia, User
from core.forms import EventoForm, JugadorForm, JugadorCreateForm, UserForm
from core.decorators import role_required
# Para generar PDF
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from io import BytesIO
# Para generar xl
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
# Para generar ZIP
import zipfile


# ============================================
# 1. DASHBOARD ADMINISTRATIVO
# ============================================
@login_required
@role_required('Administrativo')
def dashboard_administrativo(request):
    """
    Dashboard administrativo con KPIs y últimas solicitudes
    """
    # KPIs
    certificados_pendientes = Asistencia.objects.filter(estado='J').count()
    usuarios_activos = User.objects.filter(is_active=True).count()
    documentos_subidos = 0  # Implementar según tu modelo de documentos
    eventos_proximos = Evento.objects.filter(fecha__gte=timezone.now().date()).count()
    
    # Últimas solicitudes de justificación
    solicitudes_recientes = Asistencia.objects.filter(
        estado='J'
    ).select_related('jugador__user', 'evento').order_by('-id')[:10]
    
    # Preparar datos para el template
    solicitudes_data = []
    for asist in solicitudes_recientes:
        solicitudes_data.append({
            'id': asist.id,
            'tipo': 'Justificación',
            'solicitante': asist.jugador.user.get_full_name(),
            'evento': asist.evento.nombre,
            'fecha': asist.evento.fecha,
            'estado': 'Pendiente'
        })
    
    context = {
        'certificados_pendientes': certificados_pendientes,
        'usuarios_activos': usuarios_activos,
        'documentos_subidos': documentos_subidos,
        'eventos_proximos': eventos_proximos,
        'solicitudes_recientes': solicitudes_data,
    }
    
    return render(request, 'administrativo/dashboard.html', context)

# ============================================
# GESTIÓN DE CERTIFICADOS
# ============================================
@login_required
@role_required('Administrativo')
def gestion_certificados(request):
    from django.db.models import Q
    q = request.GET.get('q', '')
    categoria_id = request.GET.get('categoria', '')

    jugadores_qs = Jugador.objects.select_related('user', 'categoria').filter(activo=True)
    if q:
        jugadores_qs = jugadores_qs.filter(
            Q(user__first_name__icontains=q) |
            Q(user__last_name__icontains=q) |
            Q(rut__icontains=q) |
            Q(numero__icontains=q)
        )
    if categoria_id:
        jugadores_qs = jugadores_qs.filter(categoria_id=categoria_id)

    jugadores = [{
        'id': j.id,
        'numero': j.numero,
        'nombre': j.user.get_full_name(),
        'rut': j.rut or 'N/A',
        'categoria': j.categoria.nombre if j.categoria else 'Sin categoría',
        'activo': j.activo,
    } for j in jugadores_qs.order_by('id')]

    # Ajusta estos valores al contenido real de tu base
    eventos_disponibles = Evento.objects.filter(
        Q(tipo__iexact='P') | Q(tipo__iexact='T')
    ).order_by('-fecha')[:100]

    categorias = Categoria.objects.all().order_by('nombre')

    context = {
        'jugadores': jugadores,
        'categorias': categorias,
        'eventos_disponibles': eventos_disponibles,
        'filtros': {'q': q, 'categoria': categoria_id},
    }
    return render(request, 'administrativo/certificados.html', context)

@login_required
@role_required('Administrativo')
def certificado_pertenencia(request, jugador_id):
    """
    Genera PDF de certificado de pertenencia al club
    """
    jugador = get_object_or_404(Jugador, pk=jugador_id)
    
    # Crear PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1*inch, bottomMargin=1*inch)
    
    # Estilos
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1e40af'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['BodyText'],
        fontSize=12,
        alignment=TA_JUSTIFY,
        spaceAfter=12,
        leading=18
    )
    
    # Contenido
    story = []
    
    # Título
    story.append(Spacer(1, 0.5*inch))
    story.append(Paragraph("CERTIFICADO DE PERTENENCIA", title_style))
    story.append(Spacer(1, 0.3*inch))
    
    # Cuerpo
    fecha_actual = date.today().strftime("%d de %B de %Y")
    
    texto = f"""
    El Club Deportivo Sur Volley, con domicilio en [Dirección del Club], 
    certifica que <b>{jugador.user.get_full_name()}</b>, RUT <b>{jugador.rut or 'N/A'}</b>, 
    es jugador activo de nuestra institución, perteneciente a la categoría <b>{jugador.categoria.nombre if jugador.categoria else 'Sin categoría'}</b>, 
    con el número de camiseta <b>#{jugador.numero}</b>.
    <br/><br/>
    El presente certificado se extiende a petición del interesado para los fines que estime conveniente.
    <br/><br/>
    Fecha de emisión: {fecha_actual}
    """
    
    story.append(Paragraph(texto, body_style))
    story.append(Spacer(1, 1*inch))
    
    # Firma
    firma_style = ParagraphStyle(
        'Firma',
        parent=styles['BodyText'],
        fontSize=11,
        alignment=TA_CENTER,
    )
    story.append(Paragraph("_" * 40, firma_style))
    story.append(Paragraph("<b>Dirección Club Sur Volley</b>", firma_style))
    story.append(Paragraph("Presidente / Director Técnico", firma_style))
    
    # Generar PDF
    doc.build(story)
    
    # Respuesta
    pdf = buffer.getvalue()
    buffer.close()
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="certificado_pertenencia_{jugador.user.last_name}.pdf"'
    response.write(pdf)
    
    return response


@login_required
@role_required('Administrativo')
def certificado_participacion(request, jugador_id):
    """
    Genera PDF de certificado de participación en evento
    """
    jugador = get_object_or_404(Jugador, pk=jugador_id)
    evento_id = request.GET.get('evento_id')
    
    if not evento_id:
        return HttpResponse("Debes seleccionar un evento", status=400)
    
    evento = get_object_or_404(Evento, pk=evento_id)
    
    # Crear PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1*inch, bottomMargin=1*inch)
    
    # Estilos
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#7c3aed'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['BodyText'],
        fontSize=12,
        alignment=TA_JUSTIFY,
        spaceAfter=12,
        leading=18
    )
    
    # Contenido
    story = []
    
    # Título
    story.append(Spacer(1, 0.5*inch))
    story.append(Paragraph("CERTIFICADO DE PARTICIPACIÓN", title_style))
    story.append(Spacer(1, 0.3*inch))
    
    # Cuerpo
    fecha_actual = date.today().strftime("%d de %B de %Y")
    fecha_evento = evento.fecha.strftime("%d de %B de %Y")
    
    texto = f"""
    El Club Deportivo Sur Volley certifica que <b>{jugador.user.get_full_name()}</b>, 
    RUT <b>{jugador.rut or 'N/A'}</b>, perteneciente a la categoría <b>{jugador.categoria.nombre if jugador.categoria else 'Sin categoría'}</b>, 
    participará en el evento <b>{evento.nombre}</b>, tipo <b>{evento.tipo}</b>, 
    que se realizará el día <b>{fecha_evento}</b> en <b>{evento.ubicacion or 'ubicación por confirmar'}</b>.
    <br/><br/>
    El jugador representa oficialmente a nuestra institución en dicha actividad deportiva.
    <br/><br/>
    Se extiende el presente certificado para ser presentado ante las instituciones que lo requieran.
    <br/><br/>
    Fecha de emisión: {fecha_actual}
    """
    
    story.append(Paragraph(texto, body_style))
    story.append(Spacer(1, 1*inch))
    
    # Firma
    firma_style = ParagraphStyle(
        'Firma',
        parent=styles['BodyText'],
        fontSize=11,
        alignment=TA_CENTER,
    )
    story.append(Paragraph("_" * 40, firma_style))
    story.append(Paragraph("<b>Dirección Club Sur Volley</b>", firma_style))
    story.append(Paragraph("Presidente / Director Técnico", firma_style))
    
    # Generar PDF
    doc.build(story)
    
    # Respuesta
    pdf = buffer.getvalue()
    buffer.close()
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="certificado_participacion_{jugador.user.last_name}_{evento.nombre}.pdf"'
    response.write(pdf)
    
    return response


@login_required
@role_required('Administrativo')
def certificados_masivos_pertenencia(request):
    """
    Genera certificados de pertenencia masivos para múltiples jugadores
    """
    if request.method == 'POST':
        jugadores_ids = request.POST.getlist('jugadores')
        
        if not jugadores_ids:
            messages.error(request, 'Debes seleccionar al menos un jugador.')
            return redirect('administrativo:gestion_certificados')
        
        # Crear un ZIP con todos los certificados
        zip_buffer = BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for jugador_id in jugadores_ids:
                try:
                    jugador = Jugador.objects.get(pk=jugador_id)
                    
                    # Generar PDF individual
                    buffer = BytesIO()
                    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1*inch, bottomMargin=1*inch)
                    
                    # Estilos
                    styles = getSampleStyleSheet()
                    title_style = ParagraphStyle(
                        'CustomTitle',
                        parent=styles['Heading1'],
                        fontSize=24,
                        textColor=colors.HexColor('#1e40af'),
                        spaceAfter=30,
                        alignment=TA_CENTER,
                        fontName='Helvetica-Bold'
                    )
                    
                    body_style = ParagraphStyle(
                        'CustomBody',
                        parent=styles['BodyText'],
                        fontSize=12,
                        alignment=TA_JUSTIFY,
                        spaceAfter=12,
                        leading=18
                    )
                    
                    # Contenido
                    story = []
                    story.append(Spacer(1, 0.5*inch))
                    story.append(Paragraph("CERTIFICADO DE PERTENENCIA", title_style))
                    story.append(Spacer(1, 0.3*inch))
                    
                    fecha_actual = date.today().strftime("%d de %B de %Y")
                    
                    texto = f"""
                    El Club Deportivo Sur Volley, con domicilio en [Dirección del Club], 
                    certifica que <b>{jugador.user.get_full_name()}</b>, RUT <b>{jugador.rut or 'N/A'}</b>, 
                    es jugador activo de nuestra institución, perteneciente a la categoría <b>{jugador.categoria.nombre if jugador.categoria else 'Sin categoría'}</b>, 
                    con el número de camiseta <b>#{jugador.numero}</b>.
                    <br/><br/>
                    El presente certificado se extiende a petición del interesado para los fines que estime conveniente.
                    <br/><br/>
                    Fecha de emisión: {fecha_actual}
                    """
                    
                    story.append(Paragraph(texto, body_style))
                    story.append(Spacer(1, 1*inch))
                    
                    # Firma
                    firma_style = ParagraphStyle(
                        'Firma',
                        parent=styles['BodyText'],
                        fontSize=11,
                        alignment=TA_CENTER,
                    )
                    story.append(Paragraph("_" * 40, firma_style))
                    story.append(Paragraph("<b>Dirección Club Sur Volley</b>", firma_style))
                    story.append(Paragraph("Presidente / Director Técnico", firma_style))
                    
                    # Generar PDF
                    doc.build(story)
                    
                    # Agregar al ZIP
                    pdf_data = buffer.getvalue()
                    buffer.close()
                    
                    filename = f"certificado_pertenencia_{jugador.user.last_name}_{jugador.user.first_name}.pdf"
                    zip_file.writestr(filename, pdf_data)
                    
                except Jugador.DoesNotExist:
                    continue
        
        zip_buffer.seek(0)
        
        response = HttpResponse(zip_buffer.getvalue(), content_type='application/zip')
        response['Content-Disposition'] = f'attachment; filename="certificados_pertenencia_masivos_{date.today().strftime("%Y%m%d")}.zip"'
        
        messages.success(request, f'Se generaron {len(jugadores_ids)} certificados de pertenencia.')
        return response
    
    return redirect('administrativo:gestion_certificados')


@login_required
@role_required('Administrativo')
def certificados_masivos_participacion(request):
    """
    Genera certificados de participación para todos los jugadores de un evento
    """
    if request.method == 'POST':
        evento_id = request.POST.get('evento_id')
        
        if not evento_id:
            messages.error(request, 'Debes seleccionar un evento.')
            return redirect('administrativo:gestion_certificados')
        
        try:
            evento = Evento.objects.get(pk=evento_id)
        except Evento.DoesNotExist:
            messages.error(request, 'El evento seleccionado no existe.')
            return redirect('administrativo:gestion_certificados')
        
        # Obtener todos los jugadores que tienen asistencia registrada para este evento
        jugadores_ids = Asistencia.objects.filter(evento=evento).values_list('jugador_id', flat=True)
        
        if not jugadores_ids:
            messages.error(request, f'No hay jugadores registrados para el evento "{evento.nombre}".')
            return redirect('administrativo:gestion_certificados')
        
        # Crear un ZIP con todos los certificados
        zip_buffer = BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for jugador_id in jugadores_ids:
                try:
                    jugador = Jugador.objects.get(pk=jugador_id)
                    
                    # Generar PDF individual
                    buffer = BytesIO()
                    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1*inch, bottomMargin=1*inch)
                    
                    # Estilos
                    styles = getSampleStyleSheet()
                    title_style = ParagraphStyle(
                        'CustomTitle',
                        parent=styles['Heading1'],
                        fontSize=24,
                        textColor=colors.HexColor('#7c3aed'),
                        spaceAfter=30,
                        alignment=TA_CENTER,
                        fontName='Helvetica-Bold'
                    )
                    
                    body_style = ParagraphStyle(
                        'CustomBody',
                        parent=styles['BodyText'],
                        fontSize=12,
                        alignment=TA_JUSTIFY,
                        spaceAfter=12,
                        leading=18
                    )
                    
                    # Contenido
                    story = []
                    story.append(Spacer(1, 0.5*inch))
                    story.append(Paragraph("CERTIFICADO DE PARTICIPACIÓN", title_style))
                    story.append(Spacer(1, 0.3*inch))
                    
                    fecha_actual = date.today().strftime("%d de %B de %Y")
                    fecha_evento = evento.fecha.strftime("%d de %B de %Y")
                    
                    texto = f"""
                    El Club Deportivo Sur Volley certifica que <b>{jugador.user.get_full_name()}</b>, 
                    RUT <b>{jugador.rut or 'N/A'}</b>, perteneciente a la categoría <b>{jugador.categoria.nombre if jugador.categoria else 'Sin categoría'}</b>, 
                    participará en el evento <b>{evento.nombre}</b>, tipo <b>{evento.tipo}</b>, 
                    que se realizará el día <b>{fecha_evento}</b> en <b>{evento.ubicacion or 'ubicación por confirmar'}</b>.
                    <br/><br/>
                    El jugador representa oficialmente a nuestra institución en dicha actividad deportiva.
                    <br/><br/>
                    Se extiende el presente certificado para ser presentado ante las instituciones que lo requieran.
                    <br/><br/>
                    Fecha de emisión: {fecha_actual}
                    """
                    
                    story.append(Paragraph(texto, body_style))
                    story.append(Spacer(1, 1*inch))
                    
                    # Firma
                    firma_style = ParagraphStyle(
                        'Firma',
                        parent=styles['BodyText'],
                        fontSize=11,
                        alignment=TA_CENTER,
                    )
                    story.append(Paragraph("_" * 40, firma_style))
                    story.append(Paragraph("<b>Dirección Club Sur Volley</b>", firma_style))
                    story.append(Paragraph("Presidente / Director Técnico", firma_style))
                    
                    # Generar PDF
                    doc.build(story)
                    
                    # Agregar al ZIP
                    pdf_data = buffer.getvalue()
                    buffer.close()
                    
                    filename = f"certificado_participacion_{jugador.user.last_name}_{jugador.user.first_name}_{evento.nombre}.pdf"
                    zip_file.writestr(filename, pdf_data)
                    
                except Jugador.DoesNotExist:
                    continue
        
        zip_buffer.seek(0)
        
        response = HttpResponse(zip_buffer.getvalue(), content_type='application/zip')
        response['Content-Disposition'] = f'attachment; filename="certificados_participacion_masivos_{evento.nombre}_{date.today().strftime("%Y%m%d")}.zip"'
        
        messages.success(request, f'Se generaron {len(jugadores_ids)} certificados de participación para el evento "{evento.nombre}".')
        return response
    
    return redirect('administrativo:gestion_certificados')


# ============================================
# GESTIÓN DE PERSONAS - YA EXISTE, MEJORAS
# ============================================
@login_required
@role_required('Administrativo')
def gestion_personas(request):
    """
    Lista, búsqueda y gestión de jugadores
    """
    q = request.GET.get('q', '')
    categoria_id = request.GET.get('categoria', '')
    estado = request.GET.get('estado', '')  # 'activo', 'inactivo', o '' para todos
    
    # Mostrar todos los jugadores por defecto, no solo activos
    jugadores_qs = Jugador.objects.select_related('user', 'categoria').all()
    
    # Filtrar por estado si se especifica
    if estado == 'activo':
        jugadores_qs = jugadores_qs.filter(activo=True)
    elif estado == 'inactivo':
        jugadores_qs = jugadores_qs.filter(activo=False)
    # Si estado está vacío, mostrar todos (activos e inactivos)
    
    if q:
        jugadores_qs = jugadores_qs.filter(
            Q(user__first_name__icontains=q) |
            Q(user__last_name__icontains=q) |
            Q(rut__icontains=q) |
            Q(numero__icontains=q)
        )
    
    if categoria_id:
        jugadores_qs = jugadores_qs.filter(categoria_id=categoria_id)
    
    jugadores = [{
        'id': j.id,
        'numero': j.numero,
        'nombre': j.user.get_full_name(),
        'rut': j.rut or 'N/A',
        'categoria': j.categoria.nombre if j.categoria else 'Sin categoría',
        'telefono': j.telefono or 'N/A',
        'activo': j.activo,
    } for j in jugadores_qs.order_by('id')]
    
    categorias = Categoria.objects.all().order_by('nombre')
    
    context = {
        'jugadores': jugadores,
        'categorias': categorias,
        'filtros': {'q': q, 'categoria': categoria_id, 'estado': estado}
    }
    
    return render(request, 'administrativo/personas.html', context)


@login_required
@role_required('Administrativo')
def jugador_detalle(request, jugador_id):
    """
    Muestra el detalle completo de un jugador
    """
    jugador = get_object_or_404(Jugador.objects.select_related('user', 'categoria'), pk=jugador_id)
    
    # Estadísticas opcionales
    from core.models import Asistencia
    total_asistencias = Asistencia.objects.filter(jugador=jugador, estado='A').count()
    total_eventos = Asistencia.objects.filter(jugador=jugador).values('evento').distinct().count()
    
    context = {
        'jugador': jugador,
        'total_asistencias': total_asistencias,
        'total_eventos': total_eventos,
    }
    
    return render(request, 'administrativo/jugador_detalle.html', context)


@login_required
@role_required('Administrativo')
def jugador_crear(request):
    """
    Crea un nuevo jugador usando el formulario combinado
    """
    if request.method == 'POST':
        form = JugadorCreateForm(request.POST)
        if form.is_valid():
            try:
                # Crear usuario con contraseña predeterminada
                user = User.objects.create_user(
                    username=form.cleaned_data['username'],
                    first_name=form.cleaned_data['first_name'],
                    last_name=form.cleaned_data['last_name'],
                    email=form.cleaned_data['email'],
                    password='jugador123'  # Contraseña predeterminada
                )
                
                # Crear jugador
                jugador = Jugador.objects.create(
                    user=user,
                    numero=form.cleaned_data['numero'],
                    rut=form.cleaned_data['rut'],
                    categoria=form.cleaned_data['categoria'],
                    telefono=form.cleaned_data['telefono'],
                    direccion=form.cleaned_data['direccion'],
                    fecha_nacimiento=form.cleaned_data['fecha_nacimiento'],
                    activo=form.cleaned_data.get('activo', True)
                )
                
                messages.success(request, f'Jugador {user.get_full_name()} creado exitosamente.')
                return redirect('administrativo:gestion_personas')
            except Exception as e:
                messages.error(request, f'Error al crear jugador: {str(e)}')
    else:
        form = JugadorCreateForm()
    
    return render(request, 'administrativo/jugador_form.html', {'form': form})


@login_required
@role_required('Administrativo')
def jugador_editar(request, jugador_id):
    """
    Edita un jugador existente usando formularios
    """
    jugador = get_object_or_404(Jugador.objects.select_related('user'), pk=jugador_id)
    
    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=jugador.user)
        jugador_form = JugadorForm(request.POST, instance=jugador)
        
        if user_form.is_valid() and jugador_form.is_valid():
            try:
                # Guardar usuario
                user = user_form.save(commit=False)
                password = user_form.cleaned_data.get('password')
                if password:
                    user.set_password(password)
                user.save()
                
                # Guardar jugador
                jugador_form.save()
                
                messages.success(request, f'Jugador {user.get_full_name()} actualizado exitosamente.')
                return redirect('administrativo:gestion_personas')
            except Exception as e:
                messages.error(request, f'Error al actualizar: {str(e)}')
    else:
        user_form = UserForm(instance=jugador.user)
        jugador_form = JugadorForm(instance=jugador)
    
    context = {
        'user_form': user_form,
        'jugador_form': jugador_form,
        'jugador': jugador,
        'editar': True
    }
    return render(request, 'administrativo/jugador_form.html', context)


@login_required
@role_required('Administrativo')
def jugador_eliminar(request, jugador_id):
    """
    Elimina un jugador de la base de datos
    """
    jugador = get_object_or_404(Jugador, pk=jugador_id)
    
    if request.method == 'POST':
        nombre_jugador = jugador.user.get_full_name()
        # Eliminar el jugador (esto también eliminará el usuario relacionado por CASCADE)
        jugador.delete()
        messages.success(request, f'Jugador {nombre_jugador} eliminado permanentemente de la base de datos.')
        return redirect('administrativo:gestion_personas')
    
    context = {'jugador': jugador}
    return render(request, 'administrativo/jugador_confirmar_eliminar.html', context)


@login_required
@role_required('Administrativo')
def exportar_jugadores(request):
    """
    Exporta jugadores a Excel con filtros aplicados
    """
    categoria_id = request.GET.get('categoria')
    estado = request.GET.get('estado', '')
    
    # Mostrar todos los jugadores por defecto
    jugadores = Jugador.objects.select_related('user', 'categoria').order_by('categoria', 'numero')
    
    # Filtrar por estado si se especifica
    if estado == 'activo':
        jugadores = jugadores.filter(activo=True)
    elif estado == 'inactivo':
        jugadores = jugadores.filter(activo=False)
    # Si estado está vacío, mostrar todos (activos e inactivos)
    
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
    headers = ['#', 'Nombre Completo', 'RUT', 'Categoría', 'Teléfono', 'Email', 'Fecha Nacimiento', 'Estado']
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
        ws.cell(row=row, column=8, value='Activo' if jugador.activo else 'Inactivo')
    
    # Ajustar anchos de columna
    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 30
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 20
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 30
    ws.column_dimensions['G'].width = 18
    ws.column_dimensions['H'].width = 12
    
    # Guardar en buffer
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="jugadores_{datetime.now().strftime("%Y%m%d")}.xlsx"'
    return response


# ===================== VISTAS PARA EVENTOS =====================

@method_decorator(login_required, name='dispatch')
@method_decorator(role_required('Administrativo'), name='dispatch')
class EventosListView(ListView):
    model = Evento
    template_name = 'administrativo/eventos.html'
    context_object_name = 'eventos'
    paginate_by = 10
    
    def get_queryset(self):
        # El administrativo puede ver todos los eventos o filtrar por sus categorías
        return Evento.objects.all().select_related('categoria', 'responsable').order_by('-fecha', '-hora')


@login_required
@role_required('Administrativo')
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
            return redirect('administrativo:eventos_list')
    else:
        form = EventoForm()
    
    return render(request, 'administrativo/evento_form.html', {
        'form': form,
        'titulo': 'Crear Evento',
        'boton': 'Crear Evento'
    })


@login_required
@role_required('Administrativo')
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
    
    return render(request, 'administrativo/evento_detalle.html', {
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
@role_required('Administrativo')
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
            return redirect('administrativo:eventos_list')
    else:
        form = EventoForm(instance=evento)
    
    return render(request, 'administrativo/evento_form.html', {
        'form': form,
        'evento': evento,
        'titulo': 'Editar Evento',
        'boton': 'Guardar Cambios'
    })


@login_required
@role_required('Administrativo')
def evento_eliminar(request, evento_id):
    """
    Vista para eliminar un evento
    """
    evento = get_object_or_404(Evento, pk=evento_id)
    
    if request.method == 'POST':
        nombre_evento = evento.nombre
        evento.delete()
        messages.success(request, f'Evento "{nombre_evento}" eliminado exitosamente.')
        return redirect('administrativo:eventos_list')
    
    return render(request, 'administrativo/evento_confirmar_eliminar.html', {'evento': evento})

