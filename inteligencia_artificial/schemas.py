
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class ResultadoAnalisisIA(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
    )

    categoria_sugerida: str = Field(
        min_length=1,
        max_length=100,
    )

    prioridad_sugerida: Literal[
        "alta",
        "media",
        "baja",
    ]

    acciones_recomendadas: list[str] = Field(
        min_length=3,
        max_length=5,
    )

    @field_validator("acciones_recomendadas")
    @classmethod
    def validar_acciones(cls, acciones):

        acciones_limpias = []
        acciones_registradas = set()

        for accion in acciones:

            accion = accion.strip()

            if not accion:
                raise ValueError(
                    "Las recomendaciones no pueden estar vacías."
                )

            if len(accion) > 300:
                raise ValueError(
                    "Cada recomendación debe tener "
                    "un máximo de 300 caracteres."
                )

            accion_normalizada = accion.casefold()

            if accion_normalizada in acciones_registradas:
                raise ValueError(
                    "Las recomendaciones no pueden estar duplicadas."
                )

            acciones_registradas.add(accion_normalizada)
            acciones_limpias.append(accion)

        return acciones_limpias
