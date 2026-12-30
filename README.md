# TicketFlow AI: Sistema de Gestión de Incidencias con IA

**Desarrollo individual | Diciembre de 2026 | Proyecto académico**

TicketFlow AI es una aplicación web orientada a centralizar la gestión de incidencias de soporte informático, incorporando inteligencia artificial para asistir en su clasificación, priorización y resolución.

El sistema integra Google Gemini para sugerir categorías, niveles de prioridad y acciones recomendadas, manteniendo la revisión humana y el control de las decisiones por parte del personal de soporte.

**Tecnologías principales:** Python · Django · Django REST Framework · SQLite · JavaScript · Google Gemini

![Pruebas](https://img.shields.io/badge/Pruebas-262_aprobadas-brightgreen)
![Cobertura](https://img.shields.io/badge/Cobertura-96%25-brightgreen)
![API](https://img.shields.io/badge/API-REST-blue)
![IA](https://img.shields.io/badge/IA-Google_Gemini-4285F4)

![Panel principal de TicketFlow AI](capturas/02-dashboard-soporte.png)

## Contexto del proyecto

TicketFlow AI surge como un proyecto académico orientado a resolver la necesidad de organizar, clasificar y gestionar solicitudes de soporte informático mediante una plataforma centralizada.

El desarrollo integra una interfaz web, una API REST, persistencia de datos, autenticación de usuarios, control de acceso por perfiles y un servicio de inteligencia artificial.

El proyecto fue desarrollado de manera individual, abarcando el diseño de la solución, la implementación frontend y backend, la integración de servicios externos, las pruebas automatizadas y la documentación técnica.

## Funcionalidades

- Autenticación mediante sesiones y control de acceso por perfiles.
- Registro, consulta y seguimiento de incidencias.
- Clasificación por categoría, prioridad y estado.
- Administración de categorías.
- Indicadores, búsqueda, filtros y paginación.
- Generación de sugerencias mediante inteligencia artificial.
- Historial de análisis asociados a cada incidencia.
- Validación de datos y pruebas automatizadas.

## Tecnologías

| Tecnología | Versión o descripción |
|---|---|
| Python | 3.13.5 |
| Django | 5.2.20 |
| Django REST Framework | 3.18.3 |
| SQLite | Base de datos relacional |
| Google Gen AI SDK | 3.8.0 |
| Pydantic | 2.14.4 |
| python-dotenv | 1.2.4 |
| HTML, CSS y JavaScript | Interfaz web |
| Git | Control de versiones |

## Galería de capturas

### Interfaz y funcionalidades

#### Inicio de sesión

![Inicio de sesión](capturas/01-login.png)

#### Panel del solicitante

Consulta de incidencias propias, indicadores de estado y filtros de búsqueda.

![Panel del solicitante](capturas/09-dashboard-solicitante.png)

#### Validación de formularios

Validación de los datos ingresados durante el registro de incidencias.

![Validación de formularios](capturas/04-validacion-formulario.png)

#### Gestión de incidencias

Clasificación, actualización de estado y registro de resoluciones.

![Gestión de incidencias](capturas/07-gestion-incidencia.png)

#### Administración de categorías

Gestión de las categorías utilizadas para clasificar las solicitudes de soporte.

![Administración de categorías](capturas/08-categorias.png)

### Integración con inteligencia artificial

#### Asistente basado en Google Gemini

Generación de sugerencias de categoría, prioridad y acciones recomendadas, sujetas a revisión humana.

![Asistente de inteligencia artificial](capturas/05-asistente-ia.png)

### API REST

#### Creación de incidencias

Registro de incidencias mediante solicitudes HTTP y respuestas en formato JSON.

![API REST - Creación de incidencias](capturas/03-api-creacion-incidencia.png)

#### Historial de análisis de inteligencia artificial

Consulta de los análisis generados y almacenados para cada incidencia.

![API REST - Historial de análisis](capturas/06-api-historial-ia.png)

## Arquitectura

La aplicación utiliza una arquitectura monolítica modular basada en el patrón MVT de Django, complementada con una API REST y una capa de servicios para la integración con inteligencia artificial.

El proyecto se organiza en tres aplicaciones principales:

- `usuarios`: autenticación y perfiles funcionales.
- `incidencias`: gestión de incidencias, categorías e interfaces.
- `inteligencia_artificial`: integración con Gemini, validación de respuestas e historial de análisis.

## Estructura del proyecto

```
TicketFlowAI/
├── config/
├── usuarios/
├── incidencias/
├── inteligencia_artificial/
├── templates/
├── static/
├── docs/
├── capturas/
├── .env.example
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## Instalación y configuración

Los siguientes comandos corresponden a un entorno Windows con PowerShell.

### 1. Crear y activar el entorno virtual

Desde la carpeta raíz del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Instalar las dependencias

```powershell
python -m pip install -r requirements.txt
```

### 3. Configurar las variables de entorno

```powershell
Copy-Item .env.example .env
```

Generar una clave secreta de Django:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Completar el archivo `.env` con los valores correspondientes:

```dotenv
SECRET_KEY=
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
```

La variable `SECRET_KEY` debe contener la clave generada anteriormente. Para utilizar el asistente de inteligencia artificial se requiere una clave válida de Gemini y acceso al modelo configurado.

El archivo `.env` no debe incorporarse al repositorio ni distribuirse con el proyecto.

### 4. Inicializar la base de datos

```powershell
python manage.py migrate
python manage.py crear_grupos
python manage.py cargar_categorias
```

### 5. Crear un administrador

```powershell
python manage.py createsuperuser
```

### 6. Iniciar el servidor de desarrollo

```powershell
python manage.py runserver --noreload
```

Direcciones de acceso:

- Aplicación: http://127.0.0.1:8000/
- Administración: http://127.0.0.1:8000/admin/

Desde el panel administrativo se deben crear las cuentas de usuario y asignarles uno de los grupos funcionales: `Solicitantes` o `Soporte`.

Las cuentas funcionales no requieren privilegios administrativos.

## Perfiles de usuario

### Solicitantes

Pueden registrar incidencias, consultar sus propios registros y editar el título y la descripción de aquellas que se encuentren pendientes.

### Soporte

Puede consultar todas las incidencias, gestionar su clasificación, actualizar estados, registrar resoluciones, eliminar incidencias, administrar categorías y utilizar el asistente de inteligencia artificial.

## Inteligencia artificial

La integración con Gemini se utiliza para generar sugerencias de categoría, prioridad y acciones recomendadas.

Antes de enviar los datos al servicio externo, se aplica un proceso de sanitización destinado a reducir la exposición de información sensible. Las respuestas se validan mediante Pydantic y reglas de negocio antes de almacenarse.

La clasificación definitiva depende del personal de soporte. Si el servicio de inteligencia artificial no está disponible, la gestión manual de incidencias puede continuar.

## Pruebas automatizadas

Para ejecutar el conjunto completo de pruebas:

```powershell
python manage.py test
```

Para verificar la configuración del proyecto:

```powershell
python manage.py check
```

Las pruebas cubren autenticación, permisos, API REST, validaciones, reglas de negocio, interfaces, seguridad e integración con inteligencia artificial.

Las pruebas automatizadas del servicio de IA utilizan respuestas controladas para evitar depender de solicitudes reales a Gemini.

### Resultados obtenidos

La versión final del proyecto fue sometida a pruebas automatizadas y verificaciones de configuración y dependencias.

| Indicador | Resultado |
|---|---:|
| Pruebas automatizadas ejecutadas | 262 |
| Pruebas aprobadas | 262 |
| Tasa de aprobación | 100 % |
| Tiempo de ejecución | 9,691 segundos |
| Cobertura global de código | 96 % |
| Cobertura de sentencias | 97 % |
| Cobertura de ramas | 92 % |

#### Ejecución de pruebas automatizadas

![Resultados de las pruebas automatizadas](capturas/10-pruebas-automatizadas.png)

#### Informe de cobertura de código

![Informe de cobertura de código](capturas/11-cobertura-codigo.png)

Los resultados permiten respaldar el funcionamiento de las funcionalidades evaluadas, incluyendo las reglas de negocio, los permisos de acceso, las validaciones de datos y la integración con inteligencia artificial.

## Seguridad

El proyecto incorpora controles de autenticación, autorización por perfil, protección CSRF, validación de entradas, consultas mediante ORM, escape de contenido HTML y protección de credenciales mediante variables de entorno.

La configuración de seguridad distingue entre los entornos de desarrollo y producción. Una publicación real requiere configurar HTTPS, dominios autorizados y mecanismos adicionales de protección.

## Documentación adicional

- [Documentación de la API REST](docs/API_REST.md).
- [Diagrama de arquitectura](docs/arquitectura.svg).

## Autor

**Gonzalo Céspedes Cuéllar**

Estudiante de Técnico Universitario en Programación Computacional — Universidad Mayor.

Proyecto desarrollado individualmente para la asignatura Framework de Desarrollo e Inteligencia Artificial, diciembre de 2026.

- [GitHub](https://github.com/GonzaloCesp)
- [LinkedIn](https://www.linkedin.com/in/gonzalocesp/)
