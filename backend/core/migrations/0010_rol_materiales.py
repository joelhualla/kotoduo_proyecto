from django.db import migrations


def renombrar(apps, schema_editor):
    """Unifica el rol «ENCARGADO DE MATERIALES» con el nombre que usa el sistema: MATERIALES."""
    Rol = apps.get_model("core", "Rol")
    viejo = Rol.objects.filter(nombre_rol__iexact="ENCARGADO DE MATERIALES").first()
    if viejo and not Rol.objects.filter(nombre_rol="MATERIALES").exists():
        viejo.nombre_rol = "MATERIALES"
        viejo.save(update_fields=["nombre_rol"])


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0009_descripcion_opcional"),
    ]

    operations = [
        migrations.RunPython(renombrar, migrations.RunPython.noop),
    ]
