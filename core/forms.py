from django import forms
from django.forms import DateInput, TimeInput, Select, TextInput, Textarea
from django.contrib.auth.models import User
from .models import Evento, Jugador, Asistencia, Nomina, Categoria


class EventoForm(forms.ModelForm):
    """
    Formulario para crear y editar eventos.
    Con widgets personalizados y formato correcto para fecha/hora.
    Solo muestra entrenadores y administradores como responsables.
    """
    
    class Meta:
        model = Evento
        fields = ['nombre', 'tipo', 'categoria', 'fecha', 'hora', 'ubicacion', 'responsable', 'descripcion', 'nomina']
        widgets = {
            'nombre': TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none',
                'placeholder': 'Nombre del evento'
            }),
            'tipo': Select(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none'
            }),
            'categoria': Select(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none'
            }),
            'fecha': DateInput(attrs={
                'type': 'date',
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none'
            }, format='%Y-%m-%d'),
            'hora': TimeInput(attrs={
                'type': 'time',
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none'
            }, format='%H:%M'),
            'ubicacion': TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none',
                'placeholder': 'Ej: Estadio Municipal, Gimnasio Corte Alto'
            }),
            'responsable': Select(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none'
            }),
            'descripcion': Textarea(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none',
                'rows': 4,
                'placeholder': 'Descripción del evento (opcional)'
            }),
            'nomina': Select(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none'
            }),
        }
        labels = {
            'nombre': 'Nombre del evento',
            'tipo': 'Tipo de evento',
            'categoria': 'Categoría',
            'fecha': 'Fecha',
            'hora': 'Hora',
            'ubicacion': 'Ubicación',
            'responsable': 'Responsable',
            'descripcion': 'Descripción',
            'nomina': 'Nómina',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filtrar las nóminas disponibles según la categoría del evento
        self.fields['nomina'].queryset = Nomina.objects.filter(
            estado='activa'
        )
        self.fields['nomina'].required = False
        
        # Asegurarse de que los formatos de fecha/hora sean correctos
        self.fields['fecha'].input_formats = ['%Y-%m-%d']
        self.fields['hora'].input_formats = ['%H:%M', '%H:%M:%S']
        
        # FILTRO: Solo mostrar entrenadores y administradores como responsables
        # Excluir jugadores (usuarios que solo tienen cuenta pero no son staff)
        self.fields['responsable'].queryset = User.objects.filter(
            is_staff=True
        ) | User.objects.filter(
            groups__name='entrenador'
        )
        self.fields['responsable'].label = 'Responsable del Evento'
        self.fields['responsable'].help_text = 'Solo se muestran entrenadores y administradores'
        
        # Si hay una instancia (editando), formatear los valores iniciales
        if self.instance and self.instance.pk:
            if self.instance.fecha:
                self.initial['fecha'] = self.instance.fecha.strftime('%Y-%m-%d')
            if self.instance.hora:
                self.initial['hora'] = self.instance.hora.strftime('%H:%M')

    def clean_nomina(self):
        nomina = self.cleaned_data.get('nomina')
        categoria = self.cleaned_data.get('categoria')
        if nomina and nomina.categoria != categoria:
            raise forms.ValidationError('La nómina seleccionada no corresponde a la categoría del evento.')
        return nomina

# ============================================
# FORMULARIOS DE USUARIO Y JUGADOR
# ============================================
class UserForm(forms.ModelForm):
    """
    Formulario para crear/editar usuarios
    """
    password = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput,
        required=False,
        help_text='Dejar vacío para mantener la contraseña actual'
    )
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'username']
        labels = {
            'first_name': 'Nombre',
            'last_name': 'Apellido',
            'email': 'Email',
            'username': 'Nombre de usuario',
        }
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Ej: Juan'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Ej: Pérez'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
                'placeholder': 'correo@ejemplo.com'
            }),
            'username': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
                'placeholder': 'nombre_usuario',
                'readonly': True  # No editable si ya existe
            }),
        }


class JugadorForm(forms.ModelForm):
    """
    Formulario para crear/editar jugadores
    """
    class Meta:
        model = Jugador
        fields = ['numero', 'rut', 'categoria', 'telefono', 'direccion', 'fecha_nacimiento', 'activo']
        labels = {
            'numero': 'Número de camiseta',
            'rut': 'RUT',
            'categoria': 'Categoría',
            'telefono': 'Teléfono',
            'direccion': 'Dirección',
            'fecha_nacimiento': 'Fecha de nacimiento',
            'activo': 'Activo',
        }
        widgets = {
            'numero': forms.NumberInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Ej: 12'
            }),
            'rut': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Ej: 12.345.678-9'
            }),
            'categoria': forms.Select(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500'
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
                'placeholder': '+56 9 1234 5678'
            }),
            'direccion': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Calle, número, ciudad'
            }),
            'fecha_nacimiento': forms.DateInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
                'type': 'date'
            }),
            'activo': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4'
            }),
        }


class JugadorCreateForm(forms.Form):
    """
    Formulario combinado para crear jugador + usuario simultáneamente
    """
    # Usuario
    username = forms.CharField(
        label='Nombre de usuario',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
            'placeholder': 'nombre_usuario'
        })
    )
    first_name = forms.CharField(
        label='Nombre',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
            'placeholder': 'Ej: Juan'
        })
    )
    last_name = forms.CharField(
        label='Apellido',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
            'placeholder': 'Ej: Pérez'
        })
    )
    email = forms.EmailField(
        label='Email',
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
            'placeholder': 'correo@ejemplo.com'
        })
    )
    
    # Jugador
    numero = forms.IntegerField(
        label='Número de camiseta',
        widget=forms.NumberInput(attrs={
            'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
            'placeholder': 'Ej: 12'
        })
    )
    rut = forms.CharField(
        label='RUT',
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
            'placeholder': 'Ej: 12.345.678-9'
        })
    )
    categoria = forms.ModelChoiceField(
        label='Categoría',
        queryset=Categoria.objects.all(),
        required=False,
        widget=forms.Select(attrs={
            'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500'
        })
    )
    telefono = forms.CharField(
        label='Teléfono',
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
            'placeholder': '+56 9 1234 5678'
        })
    )
    direccion = forms.CharField(
        label='Dirección',
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500'
        })
    )
    fecha_nacimiento = forms.DateField(
        label='Fecha de nacimiento',
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500',
            'type': 'date'
        })
    )
    activo = forms.BooleanField(
        label='Activo',
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'w-4 h-4'})
    )
    
    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('Este nombre de usuario ya existe.')
        return username
    
    def clean_numero(self):
        numero = self.cleaned_data['numero']
        if Jugador.objects.filter(numero=numero).exists():
            raise forms.ValidationError('Este número de camiseta ya está en uso.')
        return numero

class AsistenciaForm(forms.ModelForm):
    """
    Formulario para registrar asistencias
    """
    
    class Meta:
        model = Asistencia
        fields = ['jugador', 'evento', 'estado', 'motivo', 'observacion', 'justificativo']
        widgets = {
            'jugador': Select(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'
            }),
            'evento': Select(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'
            }),
            'estado': Select(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'
            }),
            'motivo': TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Ej: Enfermedad, Viaje personal'
            }),
            'observacion': Textarea(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500',
                'rows': 3,
                'placeholder': 'Detalles adicionales'
            }),
            'justificativo': forms.FileInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'
            }),
        }

class NominaForm(forms.ModelForm):
    class Meta:
        model = Nomina
        fields = ['nombre', 'categoria', 'campeonato', 'fecha_competencia', 'descripcion']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Ej: Nómina Octubre 2024'
            }),
            'categoria': forms.Select(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500'
            }),
            'campeonato': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Ej: Torneo Regional'
            }),
            'fecha_competencia': forms.DateInput(attrs={
                'type': 'date',
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500'
            }),
            'descripcion': forms.Textarea(attrs={
                'rows': 3,
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Notas adicionales'
            }),
        }
        labels = {
            'nombre': 'Nombre de la Nómina',
            'categoria': 'Categoría',
            'campeonato': 'Campeonato/Competencia',
            'fecha_competencia': 'Fecha de Competencia',
            'descripcion': 'Descripción',
        }

class AgregarJugadorNominaForm(forms.Form):
    jugadores = forms.ModelMultipleChoiceField(
        queryset=Jugador.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label='Selecciona jugadores para agregar'
    )
    
    def __init__(self, categoria, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filtrar solo jugadores de la categoría seleccionada
        self.fields['jugadores'].queryset = Jugador.objects.filter(
            categoria=categoria,
            activo=True
        ).order_by('numero')
