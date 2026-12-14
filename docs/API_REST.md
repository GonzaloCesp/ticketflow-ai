# Documentación de la API REST

## TicketFlow AI

### Dirección base

```
http://127.0.0.1:8000/api/
```

## 1. Autenticación y autorización

La API utiliza la autenticación por sesiones de Django REST Framework. Las solicitudes requieren una sesión autenticada y un perfil funcional válido.

Las operaciones que modifican información requieren un token CSRF válido, enviado mediante la cabecera `X-CSRFToken` cuando se realizan solicitudes JSON desde JavaScript.

Los datos de entrada y salida se representan principalmente mediante JSON.

## 2. Endpoints disponibles

| Método | Endpoint | Perfil autorizado | Operación |
|---|---|---|---|
| GET | `/api/incidencias/` | Solicitante y Soporte | Listar incidencias visibles |
| POST | `/api/incidencias/` | Solicitante y Soporte | Registrar incidencia |
| GET | `/api/incidencias/{id}/` | Solicitante y Soporte | Consultar incidencia visible |
| PATCH | `/api/incidencias/{id}/` | Solicitante y Soporte | Actualizar campos permitidos |
| DELETE | `/api/incidencias/{id}/` | Soporte | Eliminar incidencia |
| GET | `/api/categorias/` | Solicitante y Soporte | Listar categorías visibles |
| POST | `/api/categorias/` | Soporte | Crear categoría |
| GET | `/api/categorias/{id}/` | Solicitante y Soporte | Consultar categoría visible |
| PATCH | `/api/categorias/{id}/` | Soporte | Actualizar categoría |
| POST | `/api/incidencias/{id}/analizar/` | Soporte | Generar análisis de IA |
| GET | `/api/incidencias/{id}/analisis/` | Soporte | Consultar historial de análisis |

El identificador `{id}` corresponde a la clave primaria del recurso.

Los solicitantes solo pueden consultar sus propias incidencias y las categorías activas.

## 3. Gestión de incidencias

### Registrar incidencia

`POST /api/incidencias/`

Ejemplo de solicitud:

```json
{
    "titulo": "Error de conexión a internet",
    "descripcion": "El equipo no consigue establecer una conexión con la red institucional."
}
```

Respuesta esperada: `201 Created`.

El solicitante se determina a partir de la sesión autenticada. El estado inicial es pendiente y la categoría y prioridad permanecen sin asignar.

### Editar incidencia como solicitante

`PATCH /api/incidencias/{id}/`

```json
{
    "titulo": "Error de conexión a la red institucional",
    "descripcion": "El problema persiste después de reiniciar el equipo."
}
```

Solo se permite modificar el título y la descripción de incidencias propias que se encuentren pendientes.

### Gestionar incidencia como soporte

`PATCH /api/incidencias/{id}/`

```json
{
    "categoria": 3,
    "prioridad": "alta",
    "estado": "en_proceso"
}
```

El identificador de categoría debe corresponder a una categoría existente y activa cuando se realiza una nueva asignación.

Prioridades disponibles:

- `alta`
- `media`
- `baja`
- Cadena vacía para indicar que no está asignada.

Estados disponibles:

- `pendiente`
- `en_proceso`
- `resuelta`

Transiciones permitidas:

```
pendiente → en_proceso → resuelta
                 ↑          │
                 └──────────┘
```

Para resolver una incidencia es obligatorio proporcionar una resolución.

```json
{
    "estado": "resuelta",
    "resolucion": "Se restableció la conexión y se verificó el acceso a la red."
}
```

La fecha de resolución se establece automáticamente.

Al reabrir una incidencia se conserva la resolución anterior, pero se elimina la fecha de resolución. Para resolverla nuevamente se debe proporcionar explícitamente una resolución.

### Eliminar incidencia

`DELETE /api/incidencias/{id}/`

Operación exclusiva del personal de soporte.

Respuesta esperada: `204 No Content`.

Los análisis de inteligencia artificial asociados se eliminan junto con la incidencia.

## 4. Gestión de categorías

### Crear categoría

`POST /api/categorias/`

```json
{
    "nombre": "Impresoras y periféricos",
    "descripcion": "Problemas relacionados con dispositivos periféricos."
}
```

Respuesta esperada: `201 Created`.

El nombre debe ser único y no puede estar vacío.

### Actualizar categoría

`PATCH /api/categorias/{id}/`

```json
{
    "descripcion": "Incidencias relacionadas con impresoras y escáneres."
}
```

### Desactivar categoría

`PATCH /api/categorias/{id}/`

```json
{
    "activa": false
}
```

Las categorías se desactivan en lugar de eliminarse. De esta manera se conservan las relaciones con las incidencias previamente clasificadas.

## 5. Inteligencia artificial

### Generar análisis

`POST /api/incidencias/{id}/analizar/`

Cuerpo de la solicitud:

```json
{}
```

La operación no admite parámetros adicionales.

El sistema recupera la incidencia, sanitiza los datos que se enviarán a Gemini, solicita una respuesta estructurada, valida el resultado y almacena el análisis.

Respuesta esperada: `201 Created`.

El registro generado contiene los siguientes campos:

| Campo | Descripción |
|---|---|
| `id` | Identificador del análisis |
| `incidencia` | Identificador de la incidencia |
| `categoria_sugerida` | Categoría propuesta |
| `prioridad_sugerida` | Prioridad propuesta |
| `acciones_recomendadas` | Lista de recomendaciones |
| `fecha_analisis` | Fecha y hora de generación |
| `modelo_utilizado` | Modelo de inteligencia artificial |
| `solicitado_por` | Identificador del usuario de soporte |
| `solicitado_por_nombre` | Nombre de usuario |

La respuesta debe incluir una categoría activa, una prioridad válida y entre tres y cinco acciones recomendadas.

El análisis no modifica automáticamente la incidencia.

Si el servicio no está disponible o su respuesta no cumple las validaciones, la API devuelve un error controlado y no almacena el análisis fallido.

### Consultar historial

`GET /api/incidencias/{id}/analisis/`

Respuesta esperada: `200 OK`.

Devuelve los análisis asociados a la incidencia, ordenados desde el más reciente al más antiguo. Si no existen análisis, devuelve una lista vacía.

## 6. Códigos de respuesta

| Código | Significado |
|---|---|
| 200 | Consulta o actualización exitosa |
| 201 | Recurso creado correctamente |
| 204 | Recurso eliminado correctamente |
| 400 | Datos inválidos o incumplimiento de reglas de negocio |
| 403 | Acceso denegado, sesión no autenticada o fallo de protección CSRF |
| 404 | Recurso inexistente o no visible para el usuario |
| 405 | Método HTTP no admitido por la vista |
| 503 | Servicio de inteligencia artificial no disponible o respuesta no válida |

Según los permisos aplicados, determinados métodos no autorizados pueden devolver `403` antes de alcanzar la comprobación de métodos admitidos.

## 7. Validaciones principales

| Campo | Condición |
|---|---|
| Título | Entre 5 y 150 caracteres |
| Descripción de incidencia | Entre 10 y 2000 caracteres |
| Nombre de categoría | Obligatorio, único y hasta 100 caracteres |
| Descripción de categoría | Hasta 500 caracteres |
| Resolución | Hasta 2000 caracteres y obligatoria al resolver |
| Acciones recomendadas | Entre 3 y 5 acciones distintas, no vacías y de hasta 300 caracteres cada una |

Los serializadores restringen los campos admitidos en las operaciones de escritura. Las reglas de negocio y los modelos complementan estas validaciones.

Los ejemplos de esta documentación son ilustrativos y no representan necesariamente registros existentes en la base de datos.