from django.db import migrations

NUEVO = "Encargado de materiales"


def renombrar(apps, schema_editor):
    """El rol MATERIALES pasa a llamarse «Encargado de materiales» (los permisos no cambian)."""
    Rol = apps.get_model("core", "Rol")
    viejo = Rol.objects.filter(nombre_rol="MATERIALES").first()
    if viejo and not Rol.objects.filter(nombre_rol=NUEVO).exists():
        viejo.nombre_rol = NUEVO
        viejo.save(update_fields=["nombre_rol"])


def revertir(apps, schema_editor):
    Rol = apps.get_model("core", "Rol")
    nuevo = Rol.objects.filter(nombre_rol=NUEVO).first()
    if nuevo and not Rol.objects.filter(nombre_rol="MATERIALES").exists():
        nuevo.nombre_rol = "MATERIALES"
        nuevo.save(update_fields=["nombre_rol"])


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0012_plantillas_y_avisos"),
    ]

    operations = [
        migrations.RunPython(renombrar, revertir),
    ]
