from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinLengthValidator, MaxLengthValidator
from django.db import models
from django.db.models.functions import Lower


class Categoria(models.Model):
    nombre = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Nombre"
    )

    descripcion = models.TextField(
        blank=True,
        default="",
        validators=[MaxLengthValidator(500)],
        verbose_name="Descripción"
    )

    activa = models.BooleanField(
        default=True,
        verbose_name="Activa"
    )

    class Meta:
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        ordering = ["nombre"]

        constraints = [
            models.UniqueConstraint(
                Lower("nombre"),
                name="categoria_nombre_unico_ci"
            ),
            models.CheckConstraint(
                condition=~models.Q(nombre=""),
                name="categoria_nombre_no_vacio"
            )
        ]

    def clean_fields(self, exclude=None):
        campos_excluidos = set(exclude or [])

        for campo in ("nombre", "descripcion"):
            if campo not in campos_excluidos:
                valor = getattr(self, campo)

                if isinstance(valor, str):
                    setattr(self, campo, valor.strip())

        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()

        if not isinstance(self.nombre, str) or not self.nombre.strip():
            raise ValidationError({
                "nombre": "El nombre de la categoría es obligatorio."
            })

        categorias = Categoria.objects.exclude(pk=self.pk)

        nombre_normalizado = self.nombre.casefold()

        for nombre in categorias.values_list("nombre", flat=True):
            if nombre.strip().casefold() == nombre_normalizado:
                raise ValidationError({
                    "nombre": "Ya existe una categoría con este nombre."
                })

    def __str__(self):
        return self.nombre


class Incidencia(models.Model):

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        EN_PROCESO = "en_proceso", "En proceso"
        RESUELTA = "resuelta", "Resuelta"

    class Prioridad(models.TextChoices):
        ALTA = "alta", "Alta"
        MEDIA = "media", "Media"
        BAJA = "baja", "Baja"

    solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="incidencias_reportadas",
        verbose_name="Solicitante"
    )

    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name="incidencias",
        null=True,
        blank=True,
        default=None,
        verbose_name="Categoría"
    )

    titulo = models.CharField(
        max_length=150,
        validators=[MinLengthValidator(5)],
        verbose_name="Título"
    )

    descripcion = models.TextField(
        validators=[
            MinLengthValidator(10),
            MaxLengthValidator(2000)
        ],
        verbose_name="Descripción"
    )

    estado = models.CharField(
        max_length=10,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
        verbose_name="Estado"
    )

    prioridad = models.CharField(
        max_length=5,
        choices=Prioridad.choices,
        blank=True,
        default="",
        verbose_name="Prioridad"
    )

    resolucion = models.TextField(
        blank=True,
        default="",
        validators=[MaxLengthValidator(2000)],
        verbose_name="Resolución"
    )

    creada_en = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación"
    )

    actualizada_en = models.DateTimeField(
        auto_now=True,
        verbose_name="Última actualización"
    )

    resuelta_en = models.DateTimeField(
        null=True,
        blank=True,
        default=None,
        verbose_name="Fecha de resolución"
    )

    class Meta:
        verbose_name = "Incidencia"
        verbose_name_plural = "Incidencias"
        ordering = ["-creada_en", "-id"]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    estado__in=["pendiente", "en_proceso", "resuelta"]
                ),
                name="incidencia_estado_valido"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    prioridad__in=["", "alta", "media", "baja"]
                ),
                name="incidencia_prioridad_valida"
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        estado="resuelta",
                        resuelta_en__isnull=False
                    )
                    |
                    (
                        ~models.Q(estado="resuelta")
                        & models.Q(resuelta_en__isnull=True)
                    )
                ),
                name="incidencia_fecha_resolucion_coherente"
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(estado="resuelta")
                    | ~models.Q(resolucion="")
                ),
                name="incidencia_resolucion_obligatoria"
            )
        ]

    def clean_fields(self, exclude=None):
        campos_excluidos = set(exclude or [])

        for campo in ("titulo", "descripcion", "resolucion"):
            if campo not in campos_excluidos:
                valor = getattr(self, campo)

                if isinstance(valor, str):
                    setattr(self, campo, valor.strip())

        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()

        errores = {}

        if self.estado == self.Estado.RESUELTA:
            if (
                not isinstance(self.resolucion, str)
                or not self.resolucion.strip()
            ):
                errores["resolucion"] = (
                    "Debes registrar una resolución para "
                    "resolver la incidencia."
                )

            if self.resuelta_en is None:
                errores["resuelta_en"] = (
                    "Una incidencia resuelta debe tener "
                    "una fecha de resolución."
                )

        elif self.resuelta_en is not None:
            errores["resuelta_en"] = (
                "Una incidencia que no está resuelta "
                "no debe tener fecha de resolución."
            )

        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return self.titulo
