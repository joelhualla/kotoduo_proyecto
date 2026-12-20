from django.db import transaction
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .. import serializers as S
from ..models import Plantilla, Trabajo, registrar
from ..roles import PERMISOS
from ._base import solo


class PlantillaViewSet(viewsets.ModelViewSet):
    """Plantillas de proyecto. Todos las consultan; Administración y Coordinación las administran."""
    serializer_class = S.PlantillaSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = Plantilla.objects.prefetch_related("etapas__estado", "materiales__material")
        quiere_todas = self.request.query_params.get("todas") == "1"
        return qs if self.action != "list" or quiere_todas else qs.filter(activo=True)

    def get_permissions(self):
        if self.action in ("create", "partial_update", "destroy"):
            return [solo(*PERMISOS["plantillas"])()]
        return [IsAuthenticated()]

    @transaction.atomic
    def perform_create(self, serializer):
        p = serializer.save()
        registrar(self.request.user, "Plantilla", p.pk, "CREAR", p.nombre)

    @transaction.atomic
    def perform_update(self, serializer):
        p = serializer.save()
        registrar(self.request.user, "Plantilla", p.pk, "ACTUALIZAR", f"{p.nombre} ({'activa' if p.activo else 'desactivada'})")

    def perform_destroy(self, p):
        nombre, pk, usos = p.nombre, p.pk, Trabajo.objects.filter(plantilla=p).count()
        p.delete()  # los trabajos que la usaron conservan sus etapas; solo pierden el vínculo
        registrar(self.request.user, "Plantilla", pk, "ELIMINAR", f"{nombre} ({usos} trabajos la usaban)")
