
"use strict";

(function () {

    const asistente = document.getElementById("asistente-ia");

    if (!asistente) {
        return;
    }

    const formulario = document.getElementById(
        "formulario-gestion"
    );

    const botonGenerar = document.getElementById(
        "boton-generar-ia"
    );

    const botonAplicar = document.getElementById(
        "boton-aplicar-ia"
    );

    const botonGuardar = document.getElementById(
        "boton-guardar-gestion"
    );

    const botonEliminar = document.getElementById(
        "boton-eliminar-incidencia"
    );

    const mensaje = document.getElementById("mensaje-ia");

    const resultado = document.getElementById("resultado-ia");

    const categoria = document.getElementById("ia-categoria");

    const prioridad = document.getElementById("ia-prioridad");

    const recomendaciones = document.getElementById(
        "ia-recomendaciones"
    );

    const metadatos = document.getElementById("ia-metadatos");

    const listadoHistorial = document.getElementById(
        "ia-listado-historial"
    );

    const cantidadHistorial = document.getElementById(
        "ia-cantidad-historial"
    );

    const campoCategoria = document.getElementById("categoria");

    const campoPrioridad = document.getElementById("prioridad");

    const textoBoton = botonGenerar.querySelector("span");

    const tokenCsrf = formulario.querySelector(
        '[name="csrfmiddlewaretoken"]'
    ).value;

    const prioridades = {
        alta: "Alta",
        media: "Media",
        baja: "Baja"
    };

    let historial = [];
    let ultimoAnalisis = null;
    let operacionEnCurso = false;

    function mostrarMensaje(texto, tipo = "") {

        mensaje.className = tipo
            ? `alerta ${tipo}`
            : "alerta";

        mensaje.textContent = texto;
        mensaje.hidden = false;
    }

    function limpiarMensaje() {

        mensaje.textContent = "";
        mensaje.hidden = true;
    }

    function bloquearOperacion(bloqueada) {

        operacionEnCurso = bloqueada;

        asistente.setAttribute(
            "aria-busy",
            String(bloqueada)
        );

        botonGenerar.disabled = bloqueada;

        botonAplicar.disabled =
            bloqueada || !ultimoAnalisis;

        botonGuardar.disabled = bloqueada;
        botonEliminar.disabled = bloqueada;
    }

    function formatearFecha(fecha) {

        const valor = new Date(fecha);

        if (Number.isNaN(valor.getTime())) {
            return "Fecha no disponible";
        }

        return valor.toLocaleString("es-CL", {
            dateStyle: "short",
            timeStyle: "short"
        });
    }

    function obtenerMetadatos(analisis) {

        return (
            `${formatearFecha(analisis.fecha_analisis)} · ` +
            `${analisis.modelo_utilizado} · ` +
            `${analisis.solicitado_por_nombre}`
        );
    }

    function crearListaAcciones(acciones) {

        const lista = document.createElement("ol");

        lista.className = "ia-recomendaciones";

        for (const accion of acciones) {

            const elemento = document.createElement("li");

            elemento.textContent = accion;

            lista.appendChild(elemento);
        }

        return lista;
    }

    function mostrarUltimoAnalisis(analisis) {

        ultimoAnalisis = analisis;

        categoria.textContent = analisis.categoria_sugerida;

        prioridad.textContent =
            prioridades[analisis.prioridad_sugerida];

        prioridad.className =
            `etiqueta prioridad-${analisis.prioridad_sugerida}`;

        recomendaciones.replaceChildren();

        for (const accion of analisis.acciones_recomendadas) {

            const elemento = document.createElement("li");

            elemento.textContent = accion;

            recomendaciones.appendChild(elemento);
        }

        metadatos.textContent = obtenerMetadatos(analisis);

        resultado.hidden = false;

        botonAplicar.disabled = operacionEnCurso;
    }

    function mostrarHistorial() {

        listadoHistorial.replaceChildren();

        cantidadHistorial.textContent =
            `(${historial.length})`;

        if (historial.length === 0) {

            const texto = document.createElement("p");

            texto.className = "detalle-texto-secundario";

            texto.textContent =
                "Todavía no existen análisis para esta incidencia.";

            listadoHistorial.appendChild(texto);

            return;
        }

        for (const analisis of historial) {

            const elemento = document.createElement("details");

            elemento.className = "ia-historial-elemento";

            const encabezado = document.createElement("summary");

            encabezado.textContent =
                `${formatearFecha(analisis.fecha_analisis)} — ` +
                `${analisis.categoria_sugerida}`;

            const contenido = document.createElement("div");

            contenido.className = "ia-historial-contenido";

            const clasificacion = document.createElement("p");

            clasificacion.textContent =
                `Prioridad sugerida: ` +
                prioridades[analisis.prioridad_sugerida];

            const informacion = document.createElement("p");

            informacion.className = "ia-metadatos";

            informacion.textContent = obtenerMetadatos(analisis);

            contenido.append(
                clasificacion,
                crearListaAcciones(
                    analisis.acciones_recomendadas
                ),
                informacion
            );

            elemento.append(encabezado, contenido);

            listadoHistorial.appendChild(elemento);
        }
    }

    async function obtenerError(respuesta) {

        if (
            respuesta.status === 401 ||
            respuesta.status === 403
        ) {

            return "No tienes autorización para realizar esta operación.";
        }

        if (respuesta.status === 404) {

            return "La incidencia ya no está disponible.";
        }

        if (respuesta.status === 503) {

            const datos = await respuesta.json().catch(
                () => null
            );

            return datos && typeof datos.detalle === "string"
                ? datos.detalle
                : "El servicio de inteligencia artificial no está disponible.";
        }

        return "No fue posible completar la operación de inteligencia artificial.";
    }

    async function cargarHistorial() {

        bloquearOperacion(true);

        try {

            const respuesta = await fetch(
                asistente.dataset.apiHistorial,
                {
                    method: "GET",
                    credentials: "same-origin",
                    cache: "no-store",
                    headers: {
                        "Accept": "application/json"
                    }
                }
            );

            if (!respuesta.ok) {

                throw new Error(
                    await obtenerError(respuesta)
                );
            }

            const datos = await respuesta.json();

            if (!Array.isArray(datos)) {

                throw new Error(
                    "El historial recibido no es válido."
                );
            }

            historial = datos;

            mostrarHistorial();

            if (historial.length > 0) {

                mostrarUltimoAnalisis(historial[0]);
            }

        } catch (error) {

            listadoHistorial.textContent =
                "No fue posible consultar el historial.";

            mostrarMensaje(
                "No fue posible cargar el historial de análisis.",
                "error"
            );

        } finally {

            bloquearOperacion(false);
        }
    }

    botonGenerar.addEventListener(
        "click",
        async function () {

            if (
                operacionEnCurso ||
                formulario.dataset.operacionEnCurso === "true"
            ) {
                return;
            }

            limpiarMensaje();

            bloquearOperacion(true);

            textoBoton.textContent = "Analizando...";

            mostrarMensaje(
                "Gemini está analizando la incidencia. " +
                "Esta operación puede tardar unos segundos."
            );

            try {

                const respuesta = await fetch(
                    asistente.dataset.apiGenerar,
                    {
                        method: "POST",

                        credentials: "same-origin",

                        headers: {
                            "Content-Type": "application/json",
                            "Accept": "application/json",
                            "X-CSRFToken": tokenCsrf
                        },

                        body: JSON.stringify({})
                    }
                );

                if (respuesta.status !== 201) {

                    mostrarMensaje(
                        await obtenerError(respuesta),
                        "error"
                    );

                    return;
                }

                const analisis = await respuesta.json();

                historial.unshift(analisis);

                mostrarUltimoAnalisis(analisis);

                mostrarHistorial();

                mostrarMensaje(
                    "El análisis se generó correctamente. " +
                    "Revisa las sugerencias antes de aplicarlas.",
                    "success"
                );

            } catch (error) {

                mostrarMensaje(
                    "No fue posible completar el análisis. " +
                    "Comprueba la conexión con el servidor.",
                    "error"
                );

            } finally {

                bloquearOperacion(false);

                textoBoton.textContent = "Generar análisis";
            }
        }
    );

    botonAplicar.addEventListener(
        "click",
        function () {

            if (
                operacionEnCurso ||
                !ultimoAnalisis ||
                formulario.dataset.operacionEnCurso === "true"
            ) {
                return;
            }

            const opcionCategoria = Array.from(
                campoCategoria.options
            ).find(
                opcion =>
                    opcion.dataset.categoriaNombre ===
                    ultimoAnalisis.categoria_sugerida
            );

            const opcionPrioridad = Array.from(
                campoPrioridad.options
            ).find(
                opcion =>
                    opcion.value ===
                    ultimoAnalisis.prioridad_sugerida
            );

            if (!opcionCategoria || !opcionPrioridad) {

                mostrarMensaje(
                    "La clasificación sugerida ya no está disponible. " +
                    "Actualiza la página o realiza un nuevo análisis.",
                    "warning"
                );

                return;
            }

            campoCategoria.value = opcionCategoria.value;

            campoPrioridad.value = opcionPrioridad.value;

            campoCategoria.removeAttribute("aria-invalid");

            campoPrioridad.removeAttribute("aria-invalid");

            mostrarMensaje(
                "Las sugerencias se trasladaron al formulario. " +
                "Debes guardar los cambios para confirmar la clasificación.",
                "success"
            );

            campoCategoria.focus();

            formulario.scrollIntoView({
                behavior: "smooth",
                block: "center"
            });
        }
    );

    cargarHistorial();

})();
