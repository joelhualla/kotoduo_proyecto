"""Reglas de negocio de los trabajos, separadas de las vistas para poder probarlas."""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Prefetch, Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import AvanceEtapa, Estado, MovimientoMaterial


def etapas_de(t):
    """Etapas del trabajo en orden. Se usan solo las activas (si no queda ninguna, todas)."""
    todas = list(Estado.objects.filter(trabajos=t).order_by("orden"))
    return [e for e in todas if e.activo] or todas


def _aplicar(t, avance, etapas):
    """Recalcula `estado` (etapa más atrasada que aún tiene unidades) y `completado` (todas las unidades
    están en la última etapa) a partir de datos ya cargados, y guarda solo si algo cambió.
    `avance`: filas AvanceEtapa del trabajo (con su estado cargado). `etapas`: etapas del trabajo."""
    filas = sorted((a for a in avance if a.cantidad > 0), key=lambda a: a.estado.orden)
    etapas = sorted(etapas, key=lambda e: e.orden)
    etapas = [e for e in etapas if e.activo] or etapas
    campos = []
    if filas and filas[0].estado_id != t.estado_id:
        t.estado = filas[0].estado
        campos.append("estado")
    en_ultima = sum(f.cantidad for f in filas if etapas and f.estado_id == etapas[-1].pk)
    completado = bool(etapas) and t.cantidad_total > 0 and en_ultima == t.cantidad_total
    if completado != t.completado:
        t.completado = completado
        campos.append("completado")
    if campos:
        t.save(update_fields=campos)


def sincronizar(t):
    """Sincroniza un trabajo con sus unidades por etapa (consulta datos frescos)."""
    avance = AvanceEtapa.objects.filter(trabajo=t).select_related("estado")
    _aplicar(t, avance, Estado.objects.filter(trabajos=t))


def recalcular_todos():
    """Igual que `sincronizar`, para todos los trabajos no anulados, con una cantidad fija de consultas
    (no una por trabajo): se usa al reordenar o desactivar etapas."""
    from .models import Trabajo
    trabajos = Trabajo.objects.filter(anulado=False).select_related("estado").prefetch_related(
        Prefetch("avance", queryset=AvanceEtapa.objects.select_related("estado")), "etapas")
    for t in trabajos:
        _aplicar(t, t.avance.all(), t.etapas.all())


def ajustar_cantidad(t, nueva):
    """Cambia la cantidad total: las unidades nuevas entran a la primera etapa; solo se pueden
    quitar unidades que todavía están en la primera etapa."""
    primera = etapas_de(t)[0]
    fila, _ = AvanceEtapa.objects.select_for_update().get_or_create(trabajo=t, estado=primera)
    delta = nueva - t.cantidad_total
    if fila.cantidad + delta < 0:
        raise ValidationError({"cantidad_total": f"Solo se pueden quitar unidades que siguen en "
                                                 f"«{primera}» ({fila.cantidad} disponibles)."})
    fila.cantidad += delta
    fila.save()


def mapa_en_uso():
    return {r["estado"]: r["n"] for r in AvanceEtapa.objects.values("estado").annotate(n=Sum("cantidad"))}


def guia_de(t):
    """Orientación para el operario: qué hacer en la etapa actual y cuál sigue (según la plantilla del trabajo)."""
    etapas = sorted((e for e in t.etapas.all() if e.activo), key=lambda e: e.orden)
    if t.anulado or t.completado or not etapas:
        return None
    actual = next((e for e in etapas if e.pk == t.estado_id), None)
    if actual is None:
        return None
    sig = next((e for e in etapas if e.orden > actual.orden), None)
    inst = {}
    if t.plantilla_id:
        inst = {pe.estado_id: pe for pe in t.plantilla.etapas.all()}
    return {"etapa": actual.nombre_estado, "instruccion": inst[actual.pk].instruccion if actual.pk in inst else "",
            "siguiente": sig.nombre_estado if sig else None,
            "instruccion_siguiente": inst[sig.pk].instruccion if sig and sig.pk in inst else ""}


def fecha_estimada_de(t):
    """Fecha estimada de término: hoy + los días estimados de las etapas que aún faltan (desde la más atrasada).
    Solo existe si el trabajo tiene plantilla con tiempos definidos."""
    if not t.plantilla_id or t.completado or t.anulado:
        return None
    dias = {pe.estado_id: pe.dias_estimados for pe in t.plantilla.etapas.all()}
    etapas = sorted((e for e in t.etapas.all() if e.activo), key=lambda e: e.orden)
    restantes = [e for e in etapas if e.orden >= t.estado.orden]
    total = sum(dias.get(e.pk, 0) for e in restantes)
    if not any(dias.get(e.pk, 0) for e in etapas):
        return None
    return timezone.localdate() + timedelta(days=total)


def requerimientos_de(t):
    """Materiales que pide la plantilla para este trabajo frente a lo ya consumido y a lo que hay en bodega."""
    if not t.plantilla_id:
        return []
    neto = {}
    for m in MovimientoMaterial.objects.filter(trabajo=t):
        neto[m.material_id] = neto.get(m.material_id, Decimal(0)) + (
            m.cantidad if m.tipo_movimiento == MovimientoMaterial.SALIDA else -m.cantidad)
    filas = []
    for pm in t.plantilla.materiales.select_related("material"):
        requerido = pm.cantidad_por_unidad * t.cantidad_total
        consumido = max(neto.get(pm.material_id, Decimal(0)), Decimal(0))
        pendiente = max(requerido - consumido, Decimal(0))
        disp = pm.material.existencia_actual
        filas.append({"material": pm.material_id, "nombre": pm.material.nombre, "unidad": pm.material.unidad_medida,
                      "requerido": requerido, "consumido": consumido, "pendiente": pendiente, "disponible": disp,
                      "falta": max(pendiente - disp, Decimal(0)), "alcanza": pendiente <= disp})
    return filas
