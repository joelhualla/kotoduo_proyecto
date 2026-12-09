"""Revisa la base MySQL: tablas que no usan InnoDB y tablas que ya no pertenecen a ningún modelo.

    python manage.py revisar_bd              # solo informa
    python manage.py revisar_bd --convertir  # pasa a InnoDB las tablas que no lo son

Nunca borra tablas: las sobrantes solo se informan, para que alguien decida.
"""
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Revisa el motor de las tablas MySQL y detecta tablas sobrantes."

    def add_arguments(self, parser):
        parser.add_argument("--convertir", action="store_true", help="Convierte a InnoDB las tablas que no lo son.")

    def handle(self, *args, convertir=False, **opts):
        if connection.vendor != "mysql":
            self.stdout.write(f"La base es {connection.vendor}: no hay nada que revisar (solo aplica a MySQL).")
            return
        with connection.cursor() as c:
            c.execute("SELECT table_name, engine FROM information_schema.tables "
                      "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE' ORDER BY table_name")
            tablas = c.fetchall()
        conocidas = set(connection.introspection.django_table_names(include_views=False)) | {"django_migrations"}
        no_innodb = [t for t, motor in tablas if (motor or "").upper() != "INNODB"]
        sobrantes = [t for t, _ in tablas if t not in conocidas]

        self.stdout.write(f"{len(tablas)} tablas en la base.")
        if no_innodb:
            self.stdout.write(self.style.WARNING(
                f"{len(no_innodb)} tablas no usan InnoDB (sin transacciones, claves foráneas ni bloqueo de filas): "
                + ", ".join(no_innodb)))
            if convertir:
                with connection.cursor() as c:
                    for t in no_innodb:
                        c.execute(f"ALTER TABLE {connection.ops.quote_name(t)} ENGINE=InnoDB")
                self.stdout.write(self.style.SUCCESS("Convertidas a InnoDB."))
            else:
                self.stdout.write("Ejecuta con --convertir para pasarlas a InnoDB (haz un respaldo antes).")
        else:
            self.stdout.write(self.style.SUCCESS("Todas las tablas usan InnoDB."))
        if sobrantes:
            self.stdout.write(self.style.WARNING(
                "Tablas que no pertenecen a ningún modelo (restos de versiones anteriores): " + ", ".join(sobrantes)
                + ". Revísalas y, si no se usan, elimínalas a mano después de un respaldo."))
