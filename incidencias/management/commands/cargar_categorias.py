from django.core.management.base import BaseCommand
from django.db import transaction

from incidencias.models import Categoria


class Command(BaseCommand):
    help = "Carga las categorías iniciales de TicketFlow AI."

    @transaction.atomic
    def handle(self, *args, **options):
        categorias = [
            (
                "Hardware",
                "Problemas relacionados con equipos y componentes físicos.",
            ),
            (
                "Software",
                "Errores en aplicaciones y sistemas operativos.",
            ),
            (
                "Redes y conectividad",
                "Problemas de conexión a internet, redes locales y servicios de red.",
            ),
            (
                "Acceso y autenticación",
                "Problemas relacionados con cuentas, credenciales y acceso a sistemas.",
            ),
            (
                "Seguridad informática",
                "Incidencias relacionadas con amenazas y vulnerabilidades informáticas.",
            ),
            (
                "Otros",
                "Incidencias que no corresponden a las categorías anteriores.",
            ),
        ]

        creadas = 0
        existentes = 0

        for nombre, descripcion in categorias:
            categoria_existente = next(
                (
                    categoria
                    for categoria in Categoria.objects.all()
                    if categoria.nombre.strip().casefold() == nombre.casefold()
                ),
                None,
            )

            if categoria_existente is not None:
                existentes += 1
                self.stdout.write(f"Ya existe: {nombre}")
                continue

            categoria = Categoria(
                nombre=nombre,
                descripcion=descripcion,
                activa=True,
            )

            categoria.full_clean()
            categoria.save()

            creadas += 1

            self.stdout.write(
                self.style.SUCCESS(f"Creada: {nombre}")
            )

        self.stdout.write("\n=== RESULTADO DE LA CARGA ===")
        self.stdout.write(f"Categorías creadas: {creadas}")
        self.stdout.write(f"Categorías existentes: {existentes}")
        self.stdout.write(
            f"Total de categorías: {Categoria.objects.count()}"
        )
