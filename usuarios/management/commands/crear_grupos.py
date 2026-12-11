from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = "Crea los grupos funcionales de TicketFlow AI."

    @transaction.atomic
    def handle(self, *args, **options):
        nombres_grupos = (
            "Solicitantes",
            "Soporte",
        )

        creados = 0
        existentes = 0

        for nombre in nombres_grupos:
            grupo, creado = Group.objects.get_or_create(
                name=nombre
            )

            if creado:
                creados += 1
                self.stdout.write(
                    self.style.SUCCESS(f"Creado: {grupo.name}")
                )
            else:
                existentes += 1
                self.stdout.write(
                    f"Ya existe: {grupo.name}"
                )

        total = Group.objects.filter(
            name__in=nombres_grupos
        ).count()

        self.stdout.write("\n=== RESULTADO DE LA CARGA ===")
        self.stdout.write(f"Grupos creados: {creados}")
        self.stdout.write(f"Grupos existentes: {existentes}")
        self.stdout.write(f"Total de grupos funcionales: {total}")
