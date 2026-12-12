
"use strict";

const formularioIncidencia = document.getElementById(
    "formulario-incidencia"
);

if (formularioIncidencia) {

    const titulo = document.getElementById("titulo");
    const descripcion = document.getElementById("descripcion");

    const botonRegistrar = document.getElementById(
        "boton-registrar"
    );

    const textoBoton = botonRegistrar.querySelector("span");

    const metodo = formularioIncidencia.dataset.metodo || "POST";

    const modoEdicion = metodo === "PATCH";

    const textoOriginal = textoBoton.textContent.trim();

    const resultado = document.getElementById(
        "resultado-incidencia"
    );

    function configurarContador(campo, contadorId) {

        const contador = document.getElementById(contadorId);

        function actualizarContador() {

            contador.textContent =
                `${campo.value.length} / ${campo.maxLength}`;
        }

        campo.addEventListener("input", actualizarContador);

        actualizarContador();
    }

    configurarContador(titulo, "contador-titulo");

    configurarContador(
        descripcion,
        "contador-descripcion"
    );

    function limpiarErrores() {

        resultado.hidden = true;
        resultado.textContent = "";

        for (const campo of [titulo, descripcion]) {

            campo.removeAttribute("aria-invalid");

            const error = document.getElementById(
                `error-${campo.name}`
            );

            error.textContent = "";
            error.hidden = true;
        }
    }

    function mostrarError(mensaje) {

        resultado.textContent = mensaje;
        resultado.hidden = false;
    }

    function mostrarErroresCampos(datos) {

        for (const campo of [titulo, descripcion]) {

            if (datos[campo.name]) {

                const error = document.getElementById(
                    `error-${campo.name}`
                );

                const mensajes = datos[campo.name];

                error.textContent = Array.isArray(mensajes)
                    ? mensajes.join(" ")
                    : String(mensajes);

                error.hidden = false;

                campo.setAttribute("aria-invalid", "true");
            }
        }
    }

    formularioIncidencia.addEventListener(
        "submit",
        async function (evento) {

            evento.preventDefault();

            if (botonRegistrar.disabled) {
                return;
            }

            limpiarErrores();

            const datos = {
                titulo: titulo.value.trim(),
                descripcion: descripcion.value.trim()
            };

            const tokenCsrf = formularioIncidencia.querySelector(
                '[name="csrfmiddlewaretoken"]'
            ).value;

            botonRegistrar.disabled = true;
            textoBoton.textContent = modoEdicion
                ? "Guardando..."
                : "Registrando...";

            let registrada = false;

            try {

                const respuesta = await fetch(
                    formularioIncidencia.dataset.apiUrl,
                    {
                        method: metodo,

                        credentials: "same-origin",

                        headers: {
                            "Content-Type": "application/json",
                            "Accept": "application/json",
                            "X-CSRFToken": tokenCsrf
                        },

                        body: JSON.stringify(datos)
                    }
                );

                if (respuesta.status === (modoEdicion ? 200 : 201)) {

                    registrada = true;

                    window.location.assign(
                        formularioIncidencia.dataset.destino
                    );

                    return;
                }

                if (respuesta.status === 400) {

                    const errores = await respuesta.json();

                    mostrarErroresCampos(errores);

                    mostrarError(
                        "Revisa la información ingresada antes de continuar."
                    );

                } else if (
                    respuesta.status === 401 ||
                    respuesta.status === 403
                ) {

                    mostrarError(
                        "No tienes autorización para realizar esta operación. " +
                        "Comprueba que tu sesión siga activa."
                    );

                } else {

                    mostrarError(
                        modoEdicion
                            ? "No fue posible actualizar la incidencia. Inténtalo nuevamente."
                            : "No fue posible registrar la incidencia. Inténtalo nuevamente."
                    );
                }

            } catch (error) {

                mostrarError(
                    "No fue posible completar la solicitud. " +
                    "Comprueba la conexión con el servidor."
                );

            } finally {

                if (!registrada) {

                    botonRegistrar.disabled = false;

                    textoBoton.textContent = textoOriginal;
                }
            }
        }
    );
}
