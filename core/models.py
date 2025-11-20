from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Categoria(models.Model):
    nombre = models.CharField(max_length=50, unique=True)
    descripcion = models.TextField(blank=True)
    edad_minima = models.PositiveIntegerField(null=True, blank=True)
    edad_maxima = models.PositiveIntegerField(null=True, blank=True)
    
    def __str__(self):
        return self.nombre
    
    class Meta:
        verbose_name_plural = "Categorías"
        ordering = ['nombre']

class Jugador(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    rut = models.CharField(max_length=12, unique=True, null=True, blank=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.SET_NULL, null=True, blank=True, related_name='jugadores')
    numero = models.PositiveIntegerField()
    fecha_nacimiento = models.DateField(null=True, blank=True)
    telefono = models.CharField(max_length=15, blank=True)
    direccion = models.CharField(max_length=200, blank=True)
    activo = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.user.get_full_name()} - #{self.numero}"
    
    class Meta:
        verbose_name_plural = "Jugadores"
        ordering = ['numero']

class Nomina(models.Model):
    """
    Modelo para gestionar las nóminas de campeonatos/competencias.
    Una nómina es el listado de jugadores que participan en una competencia.
    """
    ESTADO_CHOICES = [
        ('borrador', 'Borrador'),
        ('activa', 'Activa'),
        ('archivada', 'Archivada'),
        ('cancelada', 'Cancelada'),
    ]
    
    nombre = models.CharField(max_length=150)  # Ej: "Nómina Octubre 2024"
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE, related_name='nominas')
    campeonato = models.CharField(max_length=150, blank=True)  # Ej: "Torneo Regional"
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='nominas_creadas')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='borrador')
    fecha_competencia = models.DateField(null=True, blank=True)  # Fecha del campeonato
    version = models.PositiveIntegerField(default=1)  # Control de versiones
    descripcion = models.TextField(blank=True)
    
    class Meta:
        verbose_name_plural = "Nóminas"
        ordering = ['-fecha_creacion']
        unique_together = ('categoria', 'campeonato', 'version')
    
    def __str__(self):
        return f"{self.nombre} - {self.categoria} (v{self.version})"
    
    @property
    def total_jugadores(self):
        """Retorna el total de jugadores en la nómina"""
        return self.detalles.count()
    
    @property
    def jugadores_participantes(self):
        """Retorna jugadores que participan en categoría regular"""
        return self.detalles.filter(participa_categoria_superior=False).count()


class NominaDetalle(models.Model):
    """
    Detalle de jugadores en una nómina.
    Permite marcar si un jugador participa en categoría superior.
    """
    nomina = models.ForeignKey(Nomina, on_delete=models.CASCADE, related_name='detalles')
    jugador = models.ForeignKey(Jugador, on_delete=models.CASCADE)
    participa_categoria_superior = models.BooleanField(default=False)
    observaciones = models.TextField(blank=True)
    fecha_agregacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Detalles de Nóminas"
        unique_together = ('nomina', 'jugador')
        ordering = ['jugador__numero']
    
    def __str__(self):
        categoria_str = " (Cat. Superior)" if self.participa_categoria_superior else ""
        return f"{self.jugador} en {self.nomina.nombre}{categoria_str}"


class NominaHistorial(models.Model):
    """
    Auditoría de cambios en nóminas para trazabilidad.
    """
    ACCION_CHOICES = [
        ('crear', 'Crear'),
        ('editar', 'Editar'),
        ('eliminar', 'Eliminar'),
        ('activar', 'Activar'),
        ('archivar', 'Archivar'),
        ('agregar_jugador', 'Agregar Jugador'),
        ('quitar_jugador', 'Quitar Jugador'),
    ]
    
    nomina = models.ForeignKey(Nomina, on_delete=models.CASCADE, related_name='historial')
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    accion = models.CharField(max_length=20, choices=ACCION_CHOICES)
    fecha = models.DateTimeField(auto_now_add=True)
    descripcion = models.TextField(blank=True)
    cambios_anteriores = models.JSONField(default=dict, blank=True)  # Guardar valores antiguos
    
    class Meta:
        verbose_name_plural = "Historial de Nóminas"
        ordering = ['-fecha']
    
    def __str__(self):
        return f"{self.nomina} - {self.accion} por {self.usuario} ({self.fecha})"

class Evento(models.Model):
    TIPO_CHOICES = [
        ('E', 'Entrenamiento'),
        ('P', 'Partido'),
        ('T', 'Torneo'),
        ('R', 'Reunión'),
    ]
    
    nombre = models.CharField(max_length=100)
    tipo = models.CharField(max_length=1, choices=TIPO_CHOICES, default='E')
    nomina = models.ForeignKey('Nomina', null=True, blank=True, on_delete=models.SET_NULL, related_name='eventos')
    fecha = models.DateField()
    hora = models.TimeField()
    ubicacion = models.CharField(max_length=150)
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE, related_name='eventos')
    responsable = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='eventos_responsable')
    descripcion = models.TextField(blank=True)
    creado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='eventos_creados')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.nombre} - {self.fecha} {self.hora}"
    
    @property
    def tipo_display(self):
        return dict(self.TIPO_CHOICES).get(self.tipo)
    
    class Meta:
        verbose_name_plural = "Eventos"
        ordering = ['-fecha', '-hora']

class Asistencia(models.Model):
    ESTADO_CHOICES = [
        ('A', 'Asiste'),
        ('F', 'Falta'),
        ('J', 'Justificado')
    ]
    
    MOTIVO_CHOICES = [
        ('enfermedad', 'Enfermedad'),
        ('transporte', 'Problemas de transporte'),
        ('familiar', 'Compromiso familiar'),
        ('academico', 'Compromiso académico'),
        ('otro', 'Otro'),
    ]
    
    jugador = models.ForeignKey(Jugador, on_delete=models.CASCADE, related_name='asistencias')
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name='asistencias')
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, null=True, blank=True)
    motivo = models.CharField(max_length=20, choices=MOTIVO_CHOICES, blank=True)
    observacion = models.TextField(blank=True)
    justificativo = models.FileField(upload_to='justificativos/%Y/%m/', null=True, blank=True)
    hora_registro = models.DateTimeField(auto_now_add=True)
    registrado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        unique_together = ('jugador', 'evento')
        verbose_name_plural = "Asistencias"
        ordering = ['jugador__numero']
    
    def __str__(self):
        estado_display = self.get_estado_display() if self.estado else 'Sin marcar'
        return f"{self.jugador} - {self.evento.nombre} ({estado_display})"