"""Roles y permisos: única fuente de verdad. El servidor los aplica y el frontend los recibe en /api/auth/me/."""

ADMIN, COORD, MAT, TRAB = "ADMIN", "COORDINACION", "MATERIALES", "TRABAJADOR"
ROLES = (ADMIN, COORD, MAT, TRAB)

# Nombre con el que se crea cada rol en la base de datos (el código interno no cambia).
NOMBRE_EN_BD = {MAT: "Encargado de materiales"}

# Nombres alternativos con los que pudo crearse un rol en la base de datos.
ALIAS = {"ENCARGADO DE MATERIALES": MAT, "ENCARGADO_DE_MATERIALES": MAT, "ENCARGADO MATERIALES": MAT}


def normalizar(nombre):
    """Devuelve el nombre canónico del rol (p. ej. «Encargado de materiales» → MATERIALES)."""
    if not nombre:
        return None
    n = " ".join(str(nombre).upper().split())
    return ALIAS.get(n, n)

# Qué roles pueden hacer cada cosa.
PERMISOS = {
    "crear": (ADMIN, COORD, TRAB),  # registrar trabajos
    "editar": (ADMIN, COORD, TRAB),  # editar, anular y restaurar trabajos
    "seguimiento": (ADMIN, COORD, TRAB),  # mover unidades y actualizar seguimiento
    "movimientos": (ADMIN, COORD, MAT, TRAB),  # registrar movimientos de material
    "material": (ADMIN, MAT, TRAB),  # crear/editar/eliminar materiales y corregir movimientos
    "admin": (ADMIN,),  # cuentas de usuario
    "historial": (ADMIN, COORD),  # auditoría global
    "etapas": (ADMIN, COORD),  # administrar etapas
    "plantillas": (ADMIN, COORD),  # plantillas de proyecto (etapas, materiales y tiempos por tipo de trabajo)
    "avisar": (ADMIN, COORD, MAT, TRAB),  # avisar que falta o hay que reponer un insumo
    "atender_avisos": (ADMIN, COORD, MAT),  # marcar avisos de insumos como atendidos
}


def permisos_de(rol):
    return {accion: rol in roles for accion, roles in PERMISOS.items()}
