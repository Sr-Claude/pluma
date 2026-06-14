# Referencia de la API — pluma

> Documentación completa de la API pública del framework.

---

## Índice

1. [Pluma](#pluma)
2. [Tintero](#tintero)
3. [Manuscrito](#manuscrito)
4. [Plumifero](#plumifero)
5. [Vuelo y tipos de resultado](#vuelo-y-tipos-de-resultado)
6. [Plumas predefinidas](#plumas-predefinidas)
7. [Fábricas de Plumíferos](#fábricas-de-plumíferos)
8. [Proveedores](#proveedores)
9. [CLI](#cli)

---

## Pluma

```python
from pluma import Pluma
```

Una `Pluma` encapsula una función Python y la expone al LLM como herramienta invocable. El esquema JSON se genera automáticamente desde los type hints de la función.

### Constructor

```python
Pluma(
    nombre: str,
    descripcion: str,
    funcion: Callable,
    esquema_parametros: dict | None = None,
)
```

| Parámetro | Tipo | Descripción |
|---|---|---|
| `nombre` | `str` | Identificador único. El LLM lo usa para llamar a la herramienta. Usa `snake_case`. |
| `descripcion` | `str` | Descripción legible de qué hace y cuándo usarla. Crítica para que el LLM elija bien. |
| `funcion` | `Callable` | Función a ejecutar. Puede ser síncrona o `async`. |
| `esquema_parametros` | `dict \| None` | Esquema JSON personalizado. Si es `None`, se infiere de los type hints. |

### Métodos de fábrica

#### `Pluma.crear()`

```python
@classmethod
def crear(
    cls,
    nombre: str,
    descripcion: str,
    funcion: Callable,
) -> Pluma
```

Crea una `Pluma` a partir de una función, infiriendo el esquema de sus type hints.

```python
def buscar(consulta: str, max_resultados: int = 5) -> str:
    ...

pluma = Pluma.crear(
    nombre="buscar",
    descripcion="Busca información en la web.",
    funcion=buscar,
)
```

#### `Pluma.desde_funcion`

Decorador que convierte una función en `Pluma` usando su nombre y docstring.

```python
@Pluma.desde_funcion
def calcular_iva(precio: float, porcentaje: float = 21.0) -> str:
    """Calcula el IVA de un precio dado."""
    iva = precio * (porcentaje / 100)
    return f"IVA ({porcentaje}%): {iva:.2f}€ — Total: {precio + iva:.2f}€"
```

### Propiedades

| Propiedad | Tipo | Descripción |
|---|---|---|
| `nombre` | `str` | Nombre de la herramienta. |
| `descripcion` | `str` | Descripción para el LLM. |
| `es_async` | `bool` | `True` si la función es coroutine. |
| `esquema_llm` | `dict` | Esquema JSON completo en formato OpenAI tools. |

### Métodos

#### `invocar()`

```python
async def invocar(self, **kwargs) -> str
```

Ejecuta la función con los argumentos dados. Si la función es síncrona, la ejecuta directamente. Si es async, la awaita. Siempre devuelve `str`.

```python
resultado = await pluma.invocar(consulta="Python 3.13", max_resultados=3)
```

---

## Tintero

```python
from pluma import Tintero
```

Gestiona el historial de conversación. Mantiene los mensajes en orden cronológico con opción de límite de contexto.

### Constructor

```python
Tintero(
    max_mensajes: int | None = None,
    resumen: str | None = None,
)
```

| Parámetro | Tipo | Descripción |
|---|---|---|
| `max_mensajes` | `int \| None` | Máximo de mensajes a retener. `None` = sin límite. |
| `resumen` | `str \| None` | Resumen de conversación previa para contexto. |

### Métodos de escritura

```python
tintero.escribir_sistema(contenido: str) -> None
tintero.escribir_usuario(contenido: str) -> None
tintero.escribir_plumifero(contenido: str) -> None
tintero.escribir_herramienta(contenido: str) -> None
```

### Métodos de lectura

```python
# Todos los mensajes como list[dict[str, str]]
tintero.leer_todo() -> list[dict[str, str]]

# Solo mensajes de un rol específico
tintero.leer_por_rol(rol: RolMensaje) -> list[dict[str, str]]

# Número de mensajes
len(tintero)

# Vaciar todos los mensajes
tintero.vaciar() -> None
```

### `RolMensaje`

```python
from pluma import RolMensaje

RolMensaje.SISTEMA      # "system"
RolMensaje.USUARIO      # "user"
RolMensaje.PLUMIFERO    # "assistant"
RolMensaje.HERRAMIENTA  # "tool"
```

---

## Manuscrito

```python
from pluma import Manuscrito
```

Define la identidad, propósito y comportamiento de un `Plumifero`. Se serializa como prompt de sistema.

### Constructor

```python
Manuscrito(
    nombre: str,
    proposito: str,
    personalidad: str,
    tono: str = "profesional pero cálido, como un colega con una taza de café",
    idioma: str = "español",
    conocimiento_base: list[str] = [],
    restricciones: list[str] = [],
    directrices_extra: list[str] = [],
    saludo: str | None = None,
    despedida: str | None = None,
    ejemplos: list[dict[str, str]] = [],
    version: str = "1.0",
)
```

| Parámetro | Descripción |
|---|---|
| `nombre` | Nombre del Plumífero. Su identidad pública. |
| `proposito` | Su razón de ser: qué vino a hacer al mundo. |
| `personalidad` | Descripción de su carácter, estilo y forma de ser. |
| `tono` | El tono de voz que usa al hablar. |
| `idioma` | Idioma en que se comunica por defecto. |
| `conocimiento_base` | Áreas de conocimiento o habilidades específicas. |
| `restricciones` | Comportamientos que **NUNCA** debe tener. |
| `directrices_extra` | Instrucciones adicionales de comportamiento. |
| `saludo` | Mensaje de bienvenida. `None` = no saluda automáticamente. |
| `despedida` | Mensaje de cierre. |
| `ejemplos` | Pares `{"usuario": ..., "plumifero": ...}` para few-shot. |

### Generación de prompt

```python
# Prompt completo estructurado (recomendado)
prompt = manuscrito.a_prompt_sistema() -> str

# Versión compacta para modelos con contexto reducido
prompt_corto = manuscrito.a_prompt_corto() -> str
```

### API fluida (inmutable)

Todos los métodos devuelven una **nueva instancia** sin modificar la original.

```python
manuscrito_mejorado = (
    manuscrito
    .con_conocimiento("pandas", "numpy", "scikit-learn")
    .con_restriccion("No uses datos sensibles sin anonimizar")
    .con_ejemplo(
        usuario="¿Cómo normalizo una columna?",
        plumifero="Usa `df['col'] = (df['col'] - df['col'].min()) / (df['col'].max() - df['col'].min())`"
    )
)
```

### Serialización

```python
# Diccionario
datos = manuscrito.a_dict() -> dict[str, Any]
manuscrito = Manuscrito.desde_dict(datos)

# Archivo JSON
manuscrito.guardar("mi_agente.json")
manuscrito = Manuscrito.cargar("mi_agente.json")
```

### Manuscritos predefinidos

```python
from pluma import (
    MANUSCRITO_ASISTENTE,   # Plumita — asistente conversacional
    MANUSCRITO_REVISOR,     # Don Pío — revisor de código
    MANUSCRITO_MADRUGADOR,  # El Madrugador — automatización
    MANUSCRITO_POETA,       # La Pluma Lírica — poesía sobre código
)
```

---

## Plumifero

```python
from pluma import Plumifero
```

El agente de IA. Orquesta Proveedor + Manuscrito + Tintero + Plumas en una interfaz unificada.

### Constructor

```python
Plumifero(
    proveedor: Proveedor,
    manuscrito: Manuscrito | None = None,
    plumas: list[Pluma] | None = None,
    tintero: Tintero | None = None,
    max_pasos: int = 10,
    nombre: str | None = None,
)
```

| Parámetro | Tipo | Descripción |
|---|---|---|
| `proveedor` | `Proveedor` | LLM backend a usar. |
| `manuscrito` | `Manuscrito \| None` | Personalidad del agente. `None` = sin system prompt. |
| `plumas` | `list[Pluma] \| None` | Herramientas disponibles para el agente. |
| `tintero` | `Tintero \| None` | Memoria. `None` = crea un Tintero nuevo. |
| `max_pasos` | `int` | Máximo de pasos en el ciclo ReAct (default: 10). |
| `nombre` | `str \| None` | Nombre explícito. Prioridad: nombre > manuscrito.nombre > "Plumífero". |

### Propiedades

```python
agente.nombre            # str — nombre del agente
agente.plumas            # list[Pluma] — herramientas registradas
agente.plumas_disponibles  # list[str] — nombres de las herramientas
```

### Conversación

#### `dialogar()` — chat simple

```python
async def dialogar(self, mensaje: str) -> str
```

Una sola llamada al LLM, sin ciclo ReAct. Mantiene el historial entre llamadas.

```python
respuesta = await agente.dialogar("¿Qué es un generador en Python?")
```

#### `volar()` — ReAct completo

```python
async def volar(self, mensaje: str) -> ResultadoVuelo
```

Ciclo completo Razón → Actúa → Observa hasta completar la tarea o alcanzar `max_pasos`.

```python
resultado = await agente.volar("Busca las últimas noticias de Python y resúmelas")
print(resultado.mensaje_final)
```

#### `dictar()` — streaming

```python
async def dictar(self, mensaje: str) -> AsyncIterator[str]
```

Equivalente a `dialogar()` pero devuelve chunks en tiempo real.

```python
async for chunk in agente.dictar("Cuéntame sobre async/await"):
    print(chunk, end="", flush=True)
```

### Gestión de herramientas

```python
agente.emplumar(pluma: Pluma) -> Plumifero   # añade (encadenable)
agente.desplumar(nombre: str) -> Plumifero    # quita por nombre (encadenable)
```

### Memoria

```python
agente.historia() -> list[dict[str, str]]   # todos los mensajes
agente.reiniciar() -> Plumifero             # vacía la memoria (encadenable)
```

### Aliases poéticos

```python
await agente.pensar(msg)           # = dialogar()
await agente.emprender_el_vuelo(msg)  # = volar()
agente.recordar()                  # = historia()
```

---

## Vuelo y tipos de resultado

```python
from pluma import ResultadoVuelo, EstadoVuelo, Paso
```

### `ResultadoVuelo`

El resultado de `agente.volar()`. Contiene la respuesta y todas las estadísticas del ciclo ReAct.

```python
@dataclass
class ResultadoVuelo:
    mensaje_final: str          # respuesta final del agente
    pasos: list[Paso]           # pasos del ciclo ReAct
    tokens_usados: int          # tokens consumidos en total
    duracion_segundos: float    # tiempo total del vuelo
    estado: EstadoVuelo         # COMPLETADO | LIMITE_PASOS | ERROR
    error: str | None           # mensaje de error, si falló

    @property
    def exitoso(self) -> bool   # True si estado == COMPLETADO
```

### `EstadoVuelo`

```python
class EstadoVuelo(str, Enum):
    COMPLETADO   = "completado"    # el agente terminó correctamente
    LIMITE_PASOS = "limite_pasos"  # alcanzó max_pasos sin terminar
    ERROR        = "error"         # error durante el vuelo
```

### `Paso`

Un paso individual del ciclo ReAct.

```python
@dataclass
class Paso:
    pensamiento: str | None     # razonamiento interno del agente
    accion: str | None          # nombre de la herramienta invocada
    argumentos: dict            # argumentos pasados a la herramienta
    observacion: str | None     # resultado de la herramienta
    respuesta_final: str | None # respuesta si es el paso final
```

### Ejemplo de inspección

```python
resultado = await agente.volar("¿Qué archivos hay en el directorio?")

for i, paso in enumerate(resultado.pasos, 1):
    if paso.pensamiento:
        print(f"[{i}] 💭 {paso.pensamiento[:100]}")
    if paso.accion:
        print(f"[{i}] → {paso.accion}({paso.argumentos})")
    if paso.observacion:
        print(f"[{i}] ← {paso.observacion[:100]}")
    if paso.respuesta_final:
        print(f"[{i}] ✅ {paso.respuesta_final[:100]}")
```

---

## Plumas predefinidas

```python
from pluma import (
    pluma_datetime,
    pluma_leer_archivo,
    pluma_escribir_archivo,
    pluma_listar_directorio,
    pluma_shell,
    pluma_python,
    pluma_buscar_web,
)
```

### `pluma_datetime`

**Nombre LLM:** `obtener_datetime` | **Tipo:** sync

```
obtener_datetime(formato: str = "%Y-%m-%d %H:%M:%S") -> str
```

Devuelve la fecha y hora actual. El parámetro `formato` acepta cualquier directiva de `strftime`.

---

### `pluma_leer_archivo`

**Nombre LLM:** `leer_archivo` | **Tipo:** sync

```
leer_archivo(ruta: str) -> str
```

Lee el contenido de un archivo en UTF-8. Lanza `FileNotFoundError` si no existe.

---

### `pluma_escribir_archivo`

**Nombre LLM:** `escribir_archivo` | **Tipo:** sync

```
escribir_archivo(ruta: str, contenido: str) -> str
```

Escribe `contenido` en `ruta`. Crea los directorios intermedios si no existen. Sobreescribe si ya existe.

---

### `pluma_listar_directorio`

**Nombre LLM:** `listar_directorio` | **Tipo:** sync

```
listar_directorio(ruta: str = ".") -> str
```

Lista el contenido de un directorio con emojis (📄 archivos, 📁 directorios). Si está vacío devuelve "(vacío)".

---

### `pluma_shell`

**Nombre LLM:** `ejecutar_shell` | **Tipo:** async

```
ejecutar_shell(comando: str, directorio: str = ".") -> str
```

Ejecuta `comando` en el shell del sistema (`asyncio.create_subprocess_shell`). Captura stdout y stderr juntos. Devuelve la salida o el código de error si falla.

⚠️ Usa con cautela — ejecuta comandos reales en el sistema.

---

### `pluma_python`

**Nombre LLM:** `ejecutar_python` | **Tipo:** async

```
ejecutar_python(codigo: str) -> str
```

Ejecuta `codigo` Python en un subproceso aislado (`sys.executable -c`). La salida es stdout+stderr. Devuelve `[error]` con el mensaje si hay fallo.

---

### `pluma_buscar_web`

**Nombre LLM:** `buscar_web` | **Tipo:** async

```
buscar_web(consulta: str, max_resultados: int = 5) -> str
```

Busca en DuckDuckGo Instant Answers API. No requiere API key. Devuelve el resumen abstracto y hasta `max_resultados` temas relacionados. Si no hay resultados, lo indica.

---

## Fábricas de Plumíferos

```python
from pluma import crear_plumita, crear_don_pio, crear_poeta, crear_madrugador
```

Todas las fábricas aceptan `**kwargs` que se pasan directamente al constructor de `Plumifero`.

### `crear_plumita()`

```python
def crear_plumita(proveedor: Proveedor, **kwargs) -> Plumifero
```

Asistente conversacional general. Manuscrito: `MANUSCRITO_ASISTENTE`.
Plumas: `buscar_web`, `datetime`, `leer_archivo`.

### `crear_don_pio()`

```python
def crear_don_pio(proveedor: Proveedor, **kwargs) -> Plumifero
```

Revisor de código implacable. Manuscrito: `MANUSCRITO_REVISOR`.
Plumas: `leer_archivo`, `listar_directorio`.

### `crear_poeta()`

```python
def crear_poeta(proveedor: Proveedor, **kwargs) -> Plumifero
```

Poeta que escribe sobre tecnología. Manuscrito: `MANUSCRITO_POETA`.
Plumas: `buscar_web`, `datetime`.

### `crear_madrugador()`

```python
def crear_madrugador(proveedor: Proveedor, **kwargs) -> Plumifero
```

Agente de automatización con ciclo ReAct completo. Manuscrito: `MANUSCRITO_MADRUGADOR`.
Plumas: `shell`, `python`, `leer_archivo`, `escribir_archivo`, `listar_directorio`, `datetime`.

---

## Proveedores

```python
from pluma import Proveedor, RespuestaLLM, crear_proveedor
from pluma import ProveedorOllama, ProveedorOpenAI, ProveedorAnthropic
```

### Clase base abstracta `Proveedor`

Todos los proveedores implementan esta interfaz:

```python
class Proveedor(ABC):
    @abstractmethod
    async def generar(
        self,
        mensajes: list[dict[str, str]],
        herramientas: list[dict] | None = None,
    ) -> RespuestaLLM: ...

    @abstractmethod
    async def generar_stream(
        self,
        mensajes: list[dict[str, str]],
    ) -> AsyncIterator[str]: ...
```

### `RespuestaLLM`

```python
@dataclass
class RespuestaLLM:
    contenido: str                        # texto de la respuesta
    tokens_usados: int                    # tokens totales (prompt + completion)
    llamadas_herramienta: list[LlamadaHerramienta]  # herramientas solicitadas
```

### `LlamadaHerramienta`

```python
@dataclass
class LlamadaHerramienta:
    nombre: str      # nombre de la herramienta
    argumentos: dict # argumentos parseados
    id: str          # ID único de la llamada
```

### `ProveedorOllama`

```python
ProveedorOllama(
    modelo: str = "llama3.2",
    base_url: str = "http://localhost:11434",
)
```

Requiere: `pip install "pluma[ollama]"` + Ollama corriendo localmente.

### `ProveedorOpenAI`

```python
ProveedorOpenAI(
    modelo: str = "gpt-4o-mini",
    api_key: str | None = None,   # default: $OPENAI_API_KEY
)
```

Requiere: `pip install "pluma[openai]"`.

### `ProveedorAnthropic`

```python
ProveedorAnthropic(
    modelo: str = "claude-haiku-4-5-20251001",
    api_key: str | None = None,   # default: $ANTHROPIC_API_KEY
)
```

Requiere: `pip install "pluma[anthropic]"`.

### `crear_proveedor()`

```python
def crear_proveedor(nombre: str, modelo: str | None = None) -> Proveedor
```

Fábrica dinámica. `nombre` puede ser `"ollama"`, `"openai"` o `"anthropic"`.

---

## CLI

Instalada automáticamente como comando `pluma` al hacer `pip install pluma`.

### `pluma lista-plumas`

```bash
pluma lista-plumas
```

Muestra una tabla con todas las plumas predefinidas: nombre, tipo (sync/async) y descripción.

---

### `pluma conversar`

```bash
pluma conversar [OPTIONS]
```

Chat interactivo con Plumita. Escribe `salir` o Ctrl+C para terminar.

| Opción | Alias | Default | Descripción |
|---|---|---|---|
| `--proveedor` | `-p` | `ollama` | LLM backend a usar |
| `--modelo` | `-m` | según proveedor | Modelo específico |
| `--con-herramientas` | `-h` | `False` | Añade shell, Python y sistema de archivos |

---

### `pluma revisar`

```bash
pluma revisar ARCHIVO [OPTIONS]
```

Análisis de código con Don Pío. Muestra bugs, advertencias y sugerencias.

| Argumento/Opción | Descripción |
|---|---|
| `ARCHIVO` | Ruta al archivo de código a revisar |
| `--proveedor` / `-p` | LLM backend |
| `--modelo` / `-m` | Modelo específico |

---

### `pluma volar`

```bash
pluma volar TAREA [OPTIONS]
```

Ejecuta una tarea con El Madrugador usando el ciclo ReAct completo.

| Argumento/Opción | Descripción |
|---|---|
| `TAREA` | Descripción de la tarea a ejecutar |
| `--proveedor` / `-p` | LLM backend |
| `--modelo` / `-m` | Modelo específico |
| `--verbose` / `-v` | Muestra cada paso del ciclo ReAct |

---

### `pluma crear`

```bash
pluma crear [OPTIONS]
```

Wizard interactivo para crear un `Manuscrito` personalizado. Solicita nombre, propósito, personalidad, tono e idioma. Muestra el prompt generado y opcionalmente lo guarda.

| Opción | Alias | Descripción |
|---|---|---|
| `--guardar` | `-g` | Ruta `.json` donde guardar directamente |

---

## Implementar un Proveedor propio

```python
from pluma.proveedores.base import Proveedor, RespuestaLLM, LlamadaHerramienta
from typing import AsyncIterator

class ProveedorMiLLM(Proveedor):
    def __init__(self, modelo: str = "mi-modelo"):
        self.modelo = modelo
        # inicializar cliente...

    async def generar(
        self,
        mensajes: list[dict[str, str]],
        herramientas: list[dict] | None = None,
    ) -> RespuestaLLM:
        # llamar a la API...
        return RespuestaLLM(
            contenido="respuesta",
            tokens_usados=42,
            llamadas_herramienta=[],
        )

    async def generar_stream(
        self,
        mensajes: list[dict[str, str]],
    ) -> AsyncIterator[str]:
        # streaming...
        yield "fragmento"
```

---

*Documentación generada para pluma v0.1.0*
