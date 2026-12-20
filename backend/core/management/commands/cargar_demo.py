"""Carga datos ficticios para una demostración, también en producción (DEBUG=0).

    DEMO_PASSWORD=... python manage.py cargar_demo

Sin DEMO_PASSWORD no hace nada. Nunca borra datos ni cambia cuentas existentes, y los pedidos se cargan una sola vez.
"""
import os
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.models import (
    Area,
    AvanceEtapa,
    AvisoInsumo,
    Estado,
    HistorialEstado,
    Material,
    MovimientoMaterial,
    Plantilla,
    Rol,
    Trabajo,
    Usuario,
    registrar,
)
from core.roles import COORD, MAT, TRAB, normalizar
from core.servicios import sincronizar

from .seed import AREAS, ETAPAS, cargar_catalogo

MARCA = "Pedido ficticio de demostración"

CUENTAS = [
    ("coordinacion", "Coordinación", COORD, None),
    ("materiales", "Materiales", MAT, None),
    ("trabajador", "Trabajador Bordado", TRAB, "Bordado"),
    ("trabajador2", "Trabajador Sublimación", TRAB, "Sublimación"),
]

# cliente, descripción, tipo, plantilla, {nº de etapa: unidades}, área, responsable, próxima actividad,
# días desde hoy del ingreso, días desde hoy de la entrega
PEDIDOS = [
    ("Liceo Los Robles", "60 buzos con escudo bordado", "Bordado", "Uniforme bordado", {2: 20, 3: 40},
     "Bordado", "trabajador", "Terminar de bordar los escudos", -8, 7),
    ("Club Deportivo El Roble", "30 camisetas sublimadas", "Sublimación", "Camisetas sublimadas", {1: 30},
     "Sublimación", "trabajador2", "Aprobar el diseño con el club", -3, 10),
    ("Constructora Andes Sur", "25 poleras corporativas con logo", "Bordado", "Uniforme bordado", {2: 25},
     "Bordado", "trabajador", "Bordar el logo en el pecho", -12, -1),
    ("Cafetería Punto Norte", "Letrero de fachada de 2 metros", "Letreros", "Letrero publicitario", {4: 1},
     "Letreros", None, "Coordinar la entrega", -9, 1),
    ("Escuela Río Claro", "40 polerones de generación", "Bordado", "Uniforme bordado", {0: 40},
     "Bordado", None, "Confirmar tallas con el curso", 0, 14),
    ("Fundación Manos Abiertas", "50 poleras para corrida familiar", "Sublimación", "Camisetas sublimadas", {5: 50},
     "Sublimación", "trabajador2", "", -15, -4),
]


class Command(BaseCommand):
    help = "Carga cuentas y pedidos ficticios si se define DEMO_PASSWORD. No borra ni modifica lo existente."

    def handle(self, *args, **opts):
        clave = os.environ.get("DEMO_PASSWORD", "")
        if not clave:
            self.stdout.write("cargar_demo: sin DEMO_PASSWORD, no se cargan datos de demostración.")
            return
        try:
            validate_password(clave)
        except ValidationError as e:
            raise CommandError("DEMO_PASSWORD no es segura: " + " ".join(e.messages))
        with transaction.atomic():
            self._cuentas(clave)
            if Trabajo.objects.filter(observaciones=MARCA).exists():
                self.stdout.write("cargar_demo: los pedidos de demostración ya estaban cargados.")
                return
            self._pedidos()
        self.stdout.write(self.style.SUCCESS(f"cargar_demo: {len(PEDIDOS)} pedidos ficticios cargados."))

    @staticmethod
    def _cuentas(clave):
        roles = {normalizar(r.nombre_rol): r for r in Rol.objects.all()}
        for username, nombre, rol, area in CUENTAS:
            u, creado = Usuario.objects.get_or_create(username=username, defaults={
                "first_name": nombre, "rol": roles[rol],
                "area": Area.objects.get(nombre_area=area) if area else None})
            if creado:
                u.set_password(clave)
                u.save()

    @staticmethod
    def _pedidos():
        por_nombre = {e.nombre_estado: e for e in Estado.objects.all()}
        etapas = [por_nombre[n] for n in ETAPAS]
        areas = {a.nombre_area: a for a in Area.objects.filter(nombre_area__in=AREAS)}
        usuarios = {u.username: u for u in Usuario.objects.filter(username__in=[c[0] for c in CUENTAS])}
        coord, hoy = usuarios["coordinacion"], timezone.localdate()
        cargar_catalogo(etapas)
        for cliente, desc, tipo, plantilla, reparto, area, resp, prox, ingreso, entrega in PEDIDOS:
            total = sum(reparto.values())
            responsable = usuarios.get(resp)
            if responsable and responsable.area_id != areas[area].pk:
                responsable = None  # la cuenta ya existía con otra área
            t = Trabajo.objects.create(
                cliente=cliente, descripcion=desc, tipo_trabajo=tipo, cantidad_total=total, observaciones=MARCA,
                estado=etapas[min(reparto)], area_actual=areas[area], proxima_actividad=prox, responsable=responsable,
                plantilla=Plantilla.objects.filter(nombre=plantilla).first(),
                fecha_ingreso=hoy + timedelta(days=ingreso), fecha_comprometida=hoy + timedelta(days=entrega))
            t.etapas.set(etapas)
            AvanceEtapa.objects.bulk_create(
                [AvanceEtapa(trabajo=t, estado=etapas[i], cantidad=n) for i, n in reparto.items()])
            HistorialEstado.objects.create(trabajo=t, usuario=coord, estado_nuevo=etapas[0],
                                           tipo=HistorialEstado.REGISTRO,
                                           observacion=f"Trabajo registrado ({total} unidades)")
            for i, n in reparto.items():
                if i:
                    HistorialEstado.objects.create(
                        trabajo=t, usuario=responsable or coord, estado_anterior=etapas[0], estado_nuevo=etapas[i],
                        tipo=HistorialEstado.AVANCE, observacion=f"{n} de {total} unidades.")
            registrar(coord, "Trabajo", t.pk, "CREAR", f"{t.codigo} · {t.cliente}")
            sincronizar(t)

        hilo = Material.objects.select_for_update().get(nombre="Hilo de bordado negro")
        if hilo.activo and hilo.existencia_actual >= 2:
            hilo.existencia_actual -= Decimal(2)
            hilo.save(update_fields=["existencia_actual"])
            MovimientoMaterial.objects.create(
                material=hilo, usuario=usuarios["materiales"], tipo_movimiento=MovimientoMaterial.SALIDA,
                cantidad=Decimal(2), trabajo=Trabajo.objects.get(cliente="Liceo Los Robles", observaciones=MARCA))
        AvisoInsumo.objects.create(
            material=Material.objects.get(nombre="Papel de sublimación"), usuario=usuarios["trabajador2"],
            urgencia=AvisoInsumo.URGENTE, nota="Quedan pocos rollos para las camisetas del club.")
