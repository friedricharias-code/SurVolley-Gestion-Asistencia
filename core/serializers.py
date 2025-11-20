from django.contrib.auth.models import User
from rest_framework import serializers

from .models import (
    Categoria,
    Jugador,
    Evento,
    Asistencia,
    Nomina,
    NominaDetalle,
    NominaHistorial,
)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']
        read_only_fields = fields


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre', 'descripcion', 'edad_minima', 'edad_maxima']


class JugadorSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='user',
        write_only=True
    )
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)

    class Meta:
        model = Jugador
        fields = [
            'id',
            'user',
            'user_id',
            'rut',
            'categoria',
            'categoria_nombre',
            'numero',
            'fecha_nacimiento',
            'telefono',
            'direccion',
            'activo',
        ]


class EventoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)
    responsable_nombre = serializers.CharField(source='responsable.get_full_name', read_only=True)
    nomina_nombre = serializers.CharField(source='nomina.nombre', read_only=True)

    class Meta:
        model = Evento
        fields = [
            'id',
            'nombre',
            'tipo',
            'nomina',
            'nomina_nombre',
            'fecha',
            'hora',
            'ubicacion',
            'categoria',
            'categoria_nombre',
            'responsable',
            'responsable_nombre',
            'descripcion',
            'creado_por',
        ]
        read_only_fields = ['creado_por']


class AsistenciaSerializer(serializers.ModelSerializer):
    jugador_nombre = serializers.CharField(source='jugador.user.get_full_name', read_only=True)
    evento_nombre = serializers.CharField(source='evento.nombre', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    motivo_display = serializers.CharField(source='get_motivo_display', read_only=True)

    class Meta:
        model = Asistencia
        fields = [
            'id',
            'jugador',
            'jugador_nombre',
            'evento',
            'evento_nombre',
            'estado',
            'estado_display',
            'motivo',
            'motivo_display',
            'observacion',
            'justificativo',
            'hora_registro',
            'registrado_por',
        ]
        read_only_fields = ['hora_registro', 'registrado_por']


class NominaDetalleSerializer(serializers.ModelSerializer):
    jugador_nombre = serializers.CharField(source='jugador.user.get_full_name', read_only=True)
    categoria_jugador = serializers.CharField(source='jugador.categoria.nombre', read_only=True)

    class Meta:
        model = NominaDetalle
        fields = [
            'id',
            'jugador',
            'jugador_nombre',
            'categoria_jugador',
            'participa_categoria_superior',
            'observaciones',
            'fecha_agregacion',
        ]
        read_only_fields = ['fecha_agregacion']


class NominaSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)
    creado_por_nombre = serializers.CharField(source='creado_por.get_full_name', read_only=True)
    detalles = NominaDetalleSerializer(many=True, read_only=True)
    total_jugadores = serializers.IntegerField(read_only=True)

    class Meta:
        model = Nomina
        fields = [
            'id',
            'nombre',
            'categoria',
            'categoria_nombre',
            'campeonato',
            'estado',
            'fecha_competencia',
            'descripcion',
            'fecha_creacion',
            'fecha_modificacion',
            'creado_por',
            'creado_por_nombre',
            'version',
            'detalles',
            'total_jugadores',
        ]
        read_only_fields = [
            'fecha_creacion',
            'fecha_modificacion',
            'creado_por',
            'version',
        ]


class NominaHistorialSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.CharField(source='usuario.get_full_name', read_only=True)

    class Meta:
        model = NominaHistorial
        fields = [
            'id',
            'nomina',
            'usuario',
            'usuario_nombre',
            'accion',
            'fecha',
            'descripcion',
            'cambios_anteriores',
        ]
        read_only_fields = ['fecha']


