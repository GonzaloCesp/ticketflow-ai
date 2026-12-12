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


def filtrar_incidencias(incidencias, parametros):
    busqueda = parametros.get("q", "").strip()[:150]
    estado = parametros.get("estado", "")
    prioridad = parametros.get("prioridad", "")

    if estado not in Incidencia.Estado.values:
        estado = ""

    if prioridad not in Incidencia.Prioridad.values + ["sin_asignar"]:
        prioridad = ""

    if busqueda:
        incidencias = incidencias.filter(
            titulo__icontains=busqueda
        )

    if estado:
        incidencias = incidencias.filter(
            estado=estado
        )

    if prioridad == "sin_asignar":
        incidencias = incidencias.filter(
            prioridad=""
        )
    elif prioridad:
        incidencias = incidencias.filter(
            prioridad=prioridad
        )

    filtros = {
        "busqueda": busqueda,
        "estado_seleccionado": estado,
        "prioridad_seleccionada": prioridad,
        "estados": Incidencia.Estado.choices,
        "prioridades": Incidencia.Prioridad.choices,
        "filtros_activos": bool(
            busqueda or estado or prioridad
        ),
    }

    return incidencias, filtros
