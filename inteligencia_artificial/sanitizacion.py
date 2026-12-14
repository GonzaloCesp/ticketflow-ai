
import re
import unicodedata


PATRON_CREDENCIALES = re.compile(
    r"""(?i)\b(password|passwd|contraseña|contrasena|"""
    r"""clave|api[_ -]?key|token|secret[_ -]?key|secreto)"""
    r"""[ \t]*[:=][ \t]*"""
    r"""(?:"[^"\n]*"|'[^'\n]*'|[^\s,;]+)"""
)

PATRON_BEARER = re.compile(
    r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+"
)

PATRON_CLAVE_GOOGLE = re.compile(
    r"\bAIza[A-Za-z0-9_-]{35}\b"
)

PATRON_CORREO = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

PATRON_RUT = re.compile(
    r"(?<!\w)(?:\d{1,2}\.\d{3}\.\d{3}|\d{7,8})"
    r"-[\dkK](?!\w)"
)

PATRON_TELEFONO = re.compile(
    r"(?<!\d)(?:\+?56[ \t-]*)?"
    r"9(?:[ \t-]*\d){8}(?!\d)"
)


def sanitizar_texto(texto):

    texto = unicodedata.normalize("NFKC", texto)

    texto = "".join(
        caracter
        for caracter in texto
        if caracter in "\n\t"
        or unicodedata.category(caracter) not in ("Cc", "Cf")
    )

    texto = PATRON_BEARER.sub(
        "Bearer [TOKEN OCULTO]",
        texto,
    )

    texto = PATRON_CREDENCIALES.sub(
        r"\1: [CREDENCIAL OCULTA]",
        texto,
    )

    texto = PATRON_CLAVE_GOOGLE.sub(
        "[CLAVE API OCULTA]",
        texto,
    )

    texto = PATRON_CORREO.sub(
        "[CORREO OCULTO]",
        texto,
    )

    texto = PATRON_RUT.sub(
        "[RUT OCULTO]",
        texto,
    )

    texto = PATRON_TELEFONO.sub(
        "[TELEFONO OCULTO]",
        texto,
    )

    return texto.strip()
