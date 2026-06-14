"""
pluma 🐓 — Un micro-framework para agentes de IA.

    "Escribir código que escribe código."

Exporta la API pública del framework.
"""

from .proveedores import RespuestaLLM, crear_proveedor
from .vuelo import Vuelo
from .plumifero import Plumifero
from .proveedores.base import Proveedor
from .proveedores.anthropic import ProveedorAnthropic
from .proveedores.ollama import ProveedorOllama
from .proveedores.openai import ProveedorOpenAI
from .manuscrito import (
    MANUSCRITO_ASISTENTE,
    MANUSCRITO_MADRUGADOR,
    MANUSCRITO_POETA,
    MANUSCRITO_REVISOR,
    Manuscrito,
)
from .pluma import Pluma
from .tintero import Tintero
from .tipos import (
    EstadoVuelo,
    LlamadaHerramienta,
    Mensaje,
    Paso,
    ResultadoVuelo,
    RolMensaje,
)
from .predefinidos import (
    crear_don_pio,
    crear_madrugador,
    crear_plumita,
    crear_poeta,
    pluma_buscar_web,
    pluma_datetime,
    pluma_escribir_archivo,
    pluma_leer_archivo,
    pluma_listar_directorio,
    pluma_python,
    pluma_shell,
)

__version__ = "0.1.0"
__all__ = [
    # Tipos
    "Mensaje",
    "RolMensaje",
    "EstadoVuelo",
    "Paso",
    "ResultadoVuelo",
    "LlamadaHerramienta",
    # Herramientas y memoria
    "Pluma",
    "Tintero",
    # Personalidad
    "Manuscrito",
    "MANUSCRITO_ASISTENTE",
    "MANUSCRITO_REVISOR",
    "MANUSCRITO_POETA",
    "MANUSCRITO_MADRUGADOR",
    # Motor de vuelo y agente
    "Vuelo",
    "Plumifero",
    # Proveedores
    "Proveedor",
    "RespuestaLLM",
    "crear_proveedor",
    "ProveedorOllama",
    "ProveedorOpenAI",
    "ProveedorAnthropic",
    # Plumas predefinidas
    "pluma_datetime",
    "pluma_leer_archivo",
    "pluma_escribir_archivo",
    "pluma_listar_directorio",
    "pluma_shell",
    "pluma_python",
    "pluma_buscar_web",
    # Fábricas de Plumíferos predefinidos
    "crear_plumita",
    "crear_don_pio",
    "crear_poeta",
    "crear_madrugador",
]
