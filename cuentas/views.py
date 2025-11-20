from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User, Group
from django.contrib import messages

def custom_login(request):
    """
    Vista de login que acepta cualquier usuario registrado en la base de datos
    y lo redirige al panel correcto según su grupo/rol
    """
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Autenticar usuario normal de Django
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            
            # Determinar a qué dashboard redirigir según el grupo del usuario
            
            # 1. Verificar si el usuario está en el grupo 'Directiva'
            if user.groups.filter(name='Directiva').exists():
                return redirect('directiva:dashboard_directiva')
            
            # 2. Verificar si el usuario está en el grupo 'Administrativo'
            elif user.groups.filter(name='Administrativo').exists():
                return redirect('administrativo:dashboard_administrativo')
            
            # 3. Verificar si el usuario está en el grupo 'Entrenador'
            elif user.groups.filter(name='Entrenador').exists():
                return redirect('entrenador:dashboard_entrenador')
            
            # 4. Si es superusuario, mandar a directiva por defecto
            elif user.is_superuser:
                return redirect('directiva:dashboard_directiva')
            
            # 5. Por defecto (si no tiene grupo), ir al dashboard del entrenador
            else:
                return redirect('entrenador:dashboard_entrenador')
        else:
            return render(request, 'registration/login.html', {
                'error': 'Usuario o contraseña incorrectos.'
            })
    
    return render(request, 'registration/login.html')

def custom_logout(request):
    """Vista para cerrar sesión"""
    logout(request)
    messages.success(request, 'Has cerrado sesión exitosamente.')
    return redirect('cuentas:login')
