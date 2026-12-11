from usuarios.perfiles import es_solicitante, es_soporte

from .models import Categoria, Incidencia


def obtener_incidencias_visibles(usuario):
    incidencias = Incidencia.objects.select_related(
        "solicitante",
        "categoria",
    )

    if es_soporte(usuario):
        return incidencias

    if es_solicitante(usuario):
        return incidencias.filter(
            solicitante=usuario
        )

    return incidencias.none()


def obtener_categorias_visibles(usuario):
    categorias = Categoria.objects.all()

    if es_soporte(usuario):
        return categorias

    if es_solicitante(usuario):
        return categorias.filter(activa=True)

    return categorias.none()
