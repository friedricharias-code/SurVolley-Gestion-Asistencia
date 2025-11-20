from functools import wraps
from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from django.contrib import messages


def role_required(role_name):
    """
    Decorador que verifica si el usuario tiene un rol específico (grupo).
    Si no tiene el rol, redirige a su dashboard correspondiente o muestra error 403.
    El administrativo puede acceder a todas las rutas.
    
    Uso:
        @role_required('Entrenador')
        def mi_vista(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('cuentas:login')
            
            # Verificar si el usuario tiene el rol requerido
            # El administrativo puede acceder a todas las rutas
            if request.user.groups.filter(name=role_name).exists() or request.user.is_superuser or request.user.groups.filter(name='Administrativo').exists():
                return view_func(request, *args, **kwargs)
            
            # Si no tiene el rol, redirigir según su rol actual
            messages.error(request, f'No tienes permiso para acceder a esta sección.')
            
            # Determinar a dónde redirigir según el grupo del usuario
            if request.user.groups.filter(name='Directiva').exists():
                return redirect('directiva:dashboard_directiva')
            elif request.user.groups.filter(name='Administrativo').exists():
                return redirect('administrativo:dashboard_administrativo')
            elif request.user.groups.filter(name='Entrenador').exists():
                return redirect('entrenador:dashboard_entrenador')
            else:
                # Por defecto, redirigir al login
                return redirect('cuentas:login')
        
        return wrapper
    return decorator


def role_required_403(role_name):
    """
    Decorador que verifica si el usuario tiene un rol específico (grupo).
    Si no tiene el rol, retorna un error 403 Forbidden.
    El administrativo puede acceder a todas las rutas.
    
    Uso:
        @role_required_403('Entrenador')
        def mi_vista(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('cuentas:login')
            
            # Verificar si el usuario tiene el rol requerido
            # El administrativo puede acceder a todas las rutas
            if request.user.groups.filter(name=role_name).exists() or request.user.is_superuser or request.user.groups.filter(name='Administrativo').exists():
                return view_func(request, *args, **kwargs)
            
            # Si no tiene el rol, retornar 403
            return HttpResponseForbidden("No tienes permiso para acceder a este recurso.")
        
        return wrapper
    return decorator
