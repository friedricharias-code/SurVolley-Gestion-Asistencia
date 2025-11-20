def user_role(request):
    """
    Context processor que agrega el rol del usuario al contexto de todos los templates
    """
    role = None
    is_admin = False
    
    if request.user.is_authenticated:
        # Verificar si es admin (tiene acceso a todo)
        is_admin = request.user.groups.filter(name='Administrativo').exists()
        
        # Verificar en orden de prioridad
        if request.user.is_superuser:
            role = 'directiva'
        elif request.user.groups.filter(name='Directiva').exists():
            role = 'directiva'
        elif request.user.groups.filter(name='Administrativo').exists():
            role = 'administrativo'
        elif request.user.groups.filter(name='Entrenador').exists():
            role = 'entrenador'
        else:
            # Por defecto, si no tiene grupo, asumimos entrenador
            role = 'entrenador'
    
    return {
        'user_role': role,
        'is_directiva': role == 'directiva',
        'is_administrativo': role == 'administrativo',
        'is_entrenador': role == 'entrenador',
        'is_admin': is_admin,  # Admin tiene acceso a todas las funcionalidades
    }
