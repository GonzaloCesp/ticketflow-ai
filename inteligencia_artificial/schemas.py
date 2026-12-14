from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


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
