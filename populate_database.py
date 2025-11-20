"""
Script para poblar la base de datos con datos de prueba.
Ejecutar: python populate_database.py
"""

import os
import django
import sys

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'surVolley.settings')
django.setup()

from django.contrib.auth.models import User, Group
from core.models import Categoria, Jugador

def crear_categorias():
    """Crear categorías de voleibol"""
    categorias_data = [
        {'nombre': 'Sub-14', 'edad_minima': 10, 'edad_maxima': 14},
        {'nombre': 'Sub-16', 'edad_minima': 14, 'edad_maxima': 16},
        {'nombre': 'Sub-18', 'edad_minima': 16, 'edad_maxima': 18},
    ]
    
    for cat_data in categorias_data:
        cat, created = Categoria.objects.get_or_create(
            nombre=cat_data['nombre'],
            defaults={
                'edad_minima': cat_data['edad_minima'],
                'edad_maxima': cat_data['edad_maxima'],
            }
        )
        if created:
            print(f"✓ Categoría '{cat.nombre}' creada")
        else:
            print(f"• Categoría '{cat.nombre}' ya existe")
    
    return Categoria.objects.all()


def crear_usuarios_y_grupos():
    """Crear usuarios con sus respectivos grupos"""
    
    # Crear grupos si no existen
    grupos_nombres = ['Entrenador', 'Directiva', 'Administrativo']
    for nombre in grupos_nombres:
        Group.objects.get_or_create(name=nombre)
    
    usuarios_data = [
        # Entrenadores
        {
            'username': 'entrenador1',
            'email': 'entrenador1@survolley.cl',
            'password': 'entrenador123',
            'first_name': 'Carlos',
            'last_name': 'Mendoza',
            'grupo': 'Entrenador'
        },
        {
            'username': 'entrenador2',
            'email': 'entrenador2@survolley.cl',
            'password': 'entrenador123',
            'first_name': 'Patricia',
            'last_name': 'García',
            'grupo': 'Entrenador'
        },
        # Directiva
        {
            'username': 'directiva',
            'email': 'directiva@survolley.cl',
            'password': 'directiva123',
            'first_name': 'Roberto',
            'last_name': 'López',
            'grupo': 'Directiva',
            'is_superuser': True,
            'is_staff': True
        },
        # Administrativo
        {
            'username': 'admin',
            'email': 'admin@survolley.cl',
            'password': 'admin123',
            'first_name': 'Ana',
            'last_name': 'Rodríguez',
            'grupo': 'Administrativo',
            'is_staff': True
        },
    ]
    
    usuarios_creados = {}
    for user_data in usuarios_data:
        grupo_nombre = user_data.pop('grupo', 'Entrenador')
        is_superuser = user_data.pop('is_superuser', False)
        is_staff = user_data.pop('is_staff', False)
        
        user, created = User.objects.get_or_create(
            username=user_data['username'],
            defaults={
                'email': user_data['email'],
                'first_name': user_data['first_name'],
                'last_name': user_data['last_name'],
                'is_superuser': is_superuser,
                'is_staff': is_staff,
            }
        )
        
        if created:
            user.set_password(user_data['password'])
            user.save()
            print(f"✓ Usuario '{user.username}' creado (Grupo: {grupo_nombre})")
        else:
            print(f"• Usuario '{user.username}' ya existe")
        
        # Asignar al grupo
        grupo = Group.objects.get(name=grupo_nombre)
        user.groups.add(grupo)
        
        usuarios_creados[grupo_nombre] = user
    
    return usuarios_creados


def crear_jugadores(categorias):
    """Crear jugadores de prueba"""
    
    jugadores_data = [
        # Sub-14
        {
            'nombre': 'Mateo',
            'apellido': 'Sánchez',
            'numero': 1,
            'categoria': 'Sub-14',
            'rut': '21234567-K',
            'telefono': '+56912345671',
        },
        {
            'nombre': 'Diego',
            'apellido': 'Flores',
            'numero': 2,
            'categoria': 'Sub-14',
            'rut': '21234568-K',
            'telefono': '+56912345672',
        },
        {
            'nombre': 'Juan',
            'apellido': 'González',
            'numero': 3,
            'categoria': 'Sub-14',
            'rut': '21234569-K',
            'telefono': '+56912345673',
        },
        {
            'nombre': 'Pedro',
            'apellido': 'Martínez',
            'numero': 4,
            'categoria': 'Sub-14',
            'rut': '21234570-K',
            'telefono': '+56912345674',
        },
        {
            'nombre': 'Pablo',
            'apellido': 'López',
            'numero': 5,
            'categoria': 'Sub-14',
            'rut': '21234571-K',
            'telefono': '+56912345675',
        },
        {
            'nombre': 'Lucas',
            'apellido': 'Rodríguez',
            'numero': 6,
            'categoria': 'Sub-14',
            'rut': '21234572-K',
            'telefono': '+56912345676',
        },
        {
            'nombre': 'Fernando',
            'apellido': 'Herrera',
            'numero': 7,
            'categoria': 'Sub-14',
            'rut': '21234573-K',
            'telefono': '+56912345677',
        },
        {
            'nombre': 'Miguel',
            'apellido': 'Fuentes',
            'numero': 8,
            'categoria': 'Sub-14',
            'rut': '21234574-K',
            'telefono': '+56912345678',
        },
        # Sub-16
        {
            'nombre': 'Andrés',
            'apellido': 'Pérez',
            'numero': 1,
            'categoria': 'Sub-16',
            'rut': '20234567-K',
            'telefono': '+56912345679',
        },
        {
            'nombre': 'Carlos',
            'apellido': 'Silva',
            'numero': 2,
            'categoria': 'Sub-16',
            'rut': '20234568-K',
            'telefono': '+56912345680',
        },
        {
            'nombre': 'Ricardo',
            'apellido': 'Vázquez',
            'numero': 3,
            'categoria': 'Sub-16',
            'rut': '20234569-K',
            'telefono': '+56912345681',
        },
        {
            'nombre': 'Javier',
            'apellido': 'Mora',
            'numero': 4,
            'categoria': 'Sub-16',
            'rut': '20234570-K',
            'telefono': '+56912345682',
        },
        {
            'nombre': 'Héctor',
            'apellido': 'Díaz',
            'numero': 5,
            'categoria': 'Sub-16',
            'rut': '20234571-K',
            'telefono': '+56912345683',
        },
        {
            'nombre': 'Raúl',
            'apellido': 'Jiménez',
            'numero': 6,
            'categoria': 'Sub-16',
            'rut': '20234572-K',
            'telefono': '+56912345684',
        },
        {
            'nombre': 'Gabriel',
            'apellido': 'Castro',
            'numero': 7,
            'categoria': 'Sub-16',
            'rut': '20234573-K',
            'telefono': '+56912345685',
        },
        {
            'nombre': 'Eduardo',
            'apellido': 'Aguirre',
            'numero': 8,
            'categoria': 'Sub-16',
            'rut': '20234574-K',
            'telefono': '+56912345686',
        },
        # Sub-18
        {
            'nombre': 'Sergio',
            'apellido': 'Ruiz',
            'numero': 1,
            'categoria': 'Sub-18',
            'rut': '19234567-K',
            'telefono': '+56912345687',
        },
        {
            'nombre': 'Víctor',
            'apellido': 'Castillo',
            'numero': 2,
            'categoria': 'Sub-18',
            'rut': '19234568-K',
            'telefono': '+56912345688',
        },
        {
            'nombre': 'Oscar',
            'apellido': 'Navarro',
            'numero': 3,
            'categoria': 'Sub-18',
            'rut': '19234569-K',
            'telefono': '+56912345689',
        },
        {
            'nombre': 'Luis',
            'apellido': 'Vargas',
            'numero': 4,
            'categoria': 'Sub-18',
            'rut': '19234570-K',
            'telefono': '+56912345690',
        },
        {
            'nombre': 'Gonzalo',
            'apellido': 'Medina',
            'numero': 5,
            'categoria': 'Sub-18',
            'rut': '19234571-K',
            'telefono': '+56912345691',
        },
        {
            'nombre': 'Francisco',
            'apellido': 'Flores',
            'numero': 6,
            'categoria': 'Sub-18',
            'rut': '19234572-K',
            'telefono': '+56912345692',
        },
        {
            'nombre': 'Claudio',
            'apellido': 'Soto',
            'numero': 7,
            'categoria': 'Sub-18',
            'rut': '19234573-K',
            'telefono': '+56912345693',
        },
        {
            'nombre': 'Alberto',
            'apellido': 'Romero',
            'numero': 8,
            'categoria': 'Sub-18',
            'rut': '19234574-K',
            'telefono': '+56912345694',
        },
    ]
    
    jugadores_creados = 0
    for jug_data in jugadores_data:
        categoria_nombre = jug_data.pop('categoria')
        categoria = Categoria.objects.get(nombre=categoria_nombre)
        
        # Crear usuario para el jugador
        username = f"{jug_data['nombre'].lower()}.{jug_data['apellido'].lower()}".replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u')
        
        user, _ = User.objects.get_or_create(
            username=username,
            defaults={
                'email': f'{username}@survolley.cl',
                'first_name': jug_data['nombre'],
                'last_name': jug_data['apellido'],
            }
        )
        
        # Crear jugador
        jugador, created = Jugador.objects.get_or_create(
            user=user,
            categoria=categoria,
            defaults={
                'numero': jug_data['numero'],
                'rut': jug_data['rut'],
                'telefono': jug_data['telefono'],
                'activo': True,
            }
        )
        
        if created:
            jugadores_creados += 1
    
    print(f"✓ {jugadores_creados} jugadores creados")
    return Jugador.objects.all().count()


def main():
    """Función principal"""
    print("\n" + "="*60)
    print("POBLANDO BASE DE DATOS - SUR VOLLEY")
    print("="*60 + "\n")
    
    print("1. Creando categorías...")
    categorias = crear_categorias()
    print()
    
    print("2. Creando usuarios y grupos...")
    usuarios = crear_usuarios_y_grupos()
    print()
    
    print("3. Creando jugadores...")
    total_jugadores = crear_jugadores(categorias)
    print()
    
    print("="*60)
    print("✓ POBLACIÓN DE DATOS COMPLETADA")
    print("="*60)
    print("\n📋 RESUMEN:")
    print(f"  • Categorías: {categorias.count()}")
    print(f"  • Usuarios: {len(usuarios)}")
    print(f"  • Jugadores: {total_jugadores}")
    print("\n🔐 CREDENCIALES:")
    print("  Entrenador: entrenador1 / entrenador123")
    print("  Directiva:  directiva / directiva123")
    print("  Admin:      admin / admin123")
    print("\n")


if __name__ == '__main__':
    main()
