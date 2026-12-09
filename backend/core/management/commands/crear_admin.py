"""Crea el primer administrador desde variables de entorno (útil en Railway, sin consola).

    DJANGO_SUPERUSER_USERNAME=admin DJANGO_SUPERUSER_PASSWORD=... python manage.py crear_admin

Si faltan las variables, no hace nada. Si la cuenta ya existe, no la toca (nunca cambia su contraseña).
"""
import os

from django.core.management.base import BaseCommand

from core.models import Rol, Usuario
from core.roles import ADMIN


class Command(BaseCommand):
    help = "Crea el primer administrador a partir de DJANGO_SUPERUSER_USERNAME y DJANGO_SUPERUSER_PASSWORD."

    def handle(self, *args, **opts):
        nombre = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        clave = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not nombre or not clave:
            self.stdout.write("crear_admin: sin DJANGO_SUPERUSER_USERNAME/PASSWORD, no se crea administrador.")
            return
        if Usuario.objects.filter(username=nombre).exists():
            self.stdout.write(f"crear_admin: la cuenta «{nombre}» ya existe; no se modifica.")
            return
        rol = Rol.objects.filter(nombre_rol=ADMIN).first()
        Usuario.objects.create_superuser(username=nombre, password=clave,
                                         email=os.environ.get("DJANGO_SUPERUSER_EMAIL", ""), rol=rol)
        self.stdout.write(self.style.SUCCESS(f"crear_admin: administrador «{nombre}» creado."))
