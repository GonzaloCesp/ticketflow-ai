GRUPO_SOLICITANTES = "Solicitantes"
GRUPO_SOPORTE = "Soporte"

PERFIL_SOLICITANTE = "solicitante"
PERFIL_SOPORTE = "soporte"


def obtener_perfil(usuario):
    """
    Identifica el perfil funcional de un usuario.

    Retorna None cuando el usuario no posee un perfil
    funcional válido.
    """

    if (
        not usuario.is_authenticated
        or not usuario.is_active
        or usuario.is_superuser
    ):
        return None

    grupos = set(
        usuario.groups.filter(
            name__in=(
                GRUPO_SOLICITANTES,
                GRUPO_SOPORTE,
            )
        ).values_list("name", flat=True)
    )

    if grupos == {GRUPO_SOLICITANTES}:
        return PERFIL_SOLICITANTE

    if grupos == {GRUPO_SOPORTE}:
        return PERFIL_SOPORTE

    return None


def es_solicitante(usuario):
    return obtener_perfil(usuario) == PERFIL_SOLICITANTE


def es_soporte(usuario):
    return obtener_perfil(usuario) == PERFIL_SOPORTE


def tiene_perfil_valido(usuario):
    return obtener_perfil(usuario) is not None
