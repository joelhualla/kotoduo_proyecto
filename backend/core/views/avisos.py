from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .. import serializers as S
from ..models import AvisoInsumo, registrar
from ..roles import PERMISOS
from ._base import Pagina, solo


class AvisoInsumoViewSet(viewsets.ModelViewSet):
    """Avisos de insumos por agotarse o por reponer. Cualquier persona avisa; Materiales/Coordinación/Admin atienden."""
    serializer_class = S.AvisoInsumoSerializer
    pagination_class = Pagina
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        qs = AvisoInsumo.objects.select_related("material", "trabajo", "usuario", "atendido_por")
        p = self.request.query_params
        if p.get("estado") in (AvisoInsumo.ABIERTO, AvisoInsumo.ATENDIDO):
            qs = qs.filter(estado=p["estado"])
        if p.get("trabajo", "").isdigit():
            qs = qs.filter(trabajo_id=p["trabajo"])
        return qs

    def get_permissions(self):
        if self.action == "create":
            return [solo(*PERMISOS["avisar"])()]
        if self.action == "atender":
            return [solo(*PERMISOS["atender_avisos"])()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        a = serializer.save(usuario=self.request.user)
        registrar(self.request.user, "Aviso", a.pk, "CREAR",
                  f"{a.material.nombre if a.material else a.insumo} ({a.get_urgencia_display().lower()})")

    @action(detail=False, methods=["get"])
    def resumen(self, request):
        return Response({"abiertos": AvisoInsumo.objects.filter(estado=AvisoInsumo.ABIERTO).count(),
                         "urgentes": AvisoInsumo.objects.filter(estado=AvisoInsumo.ABIERTO,
                                                                urgencia=AvisoInsumo.URGENTE).count()})

    @action(detail=True, methods=["post"])
    def atender(self, request, pk=None):
        a = self.get_object()
        if a.estado == AvisoInsumo.ATENDIDO:
            raise ValidationError({"detail": "Este aviso ya fue atendido."})
        a.estado, a.atendido_por, a.fecha_atencion = AvisoInsumo.ATENDIDO, request.user, timezone.now()
        a.respuesta = str(request.data.get("respuesta", ""))[:300].strip()
        a.save(update_fields=["estado", "atendido_por", "fecha_atencion", "respuesta"])
        registrar(request.user, "Aviso", a.pk, "ATENDER", a.material.nombre if a.material else a.insumo)
        return Response(S.AvisoInsumoSerializer(a).data)
