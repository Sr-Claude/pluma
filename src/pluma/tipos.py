"""
Tipos fundamentales del ecosistema pluma.

Cada tipo tiene un nombre que honra la metáfora avícola y de escritura.
Aquí nacen las estructuras de datos que recorren todo el framework,
como la tinta que fluye por el cañón de una pluma de ganso.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ─── Roles ───────────────────────────────────────────────────────────────────


class RolMensaje(str, Enum):
    """El rol de cada voz en el manuscrito de la conversación."""

    SISTEMA = "sistema"
    PLUMIFERO = "plumifero"      # El agente (asistente)
    USUARIO = "usuario"
    HERRAMIENTA = "herramienta"  # Resultado de ejecutar una Pluma


# ─── Mensaje ─────────────────────────────────────────────────────────────────


class Mensaje(BaseModel):
    """
    Un mensaje en el tintero: la unidad mínima de comunicación.

    Cada palabra intercambiada entre el usuario y el Plumífero
    queda inmortalizada como un Mensaje con su rol, contenido y marca de tiempo.
    """

    rol: RolMensaje
    contenido: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def a_dict(self) -> dict[str, str]:
        """Convierte al formato {"role": ..., "content": ...} que esperan las APIs de LLM."""
        mapeo_roles: dict[RolMensaje, str] = {
            RolMensaje.SISTEMA: "system",
            RolMensaje.PLUMIFERO: "assistant",
            RolMensaje.USUARIO: "user",
            RolMensaje.HERRAMIENTA: "user",  # Se incorpora como contexto al siguiente turno
        }
        return {"role": mapeo_roles[self.rol], "content": self.contenido}


# ─── Estados del ciclo de vuelo ──────────────────────────────────────────────


class EstadoVuelo(str, Enum):
    """
    Los estados por los que atraviesa un Plumífero durante su vuelo.

    Como un ave que despega, planea y aterriza, el Plumífero pasa
    por fases bien definidas antes de entregar su respuesta.
    """

    EN_REPOSO = "en_reposo"       # No ha empezado aún
    PENSANDO = "pensando"         # Consultando al LLM (razón, delibera)
    ESCRIBIENDO = "escribiendo"   # Ejecutando una Pluma (actúa)
    OBSERVANDO = "observando"     # Procesando el resultado de la Pluma
    FINALIZADO = "finalizado"     # Aterrizó con éxito
    ERROR = "error"               # Algo salió mal durante el vuelo


# ─── Paso del ciclo ReAct ────────────────────────────────────────────────────


class Paso(BaseModel):
    """
    Un paso en el ciclo Razonar→Actuar→Observar (ReAct).

    Cada iteración del bucle principal del Plumífero produce un Paso
    que queda registrado en el ResultadoVuelo para trazabilidad.
    """

    numero: int
    estado: EstadoVuelo
    pensamiento: str | None = None         # Lo que razonó el LLM
    accion: str | None = None              # Nombre de la Pluma usada
    argumentos: dict[str, Any] = Field(default_factory=dict)
    observacion: str | None = None         # Resultado de la Pluma
    duracion_ms: float = 0.0


# ─── Resultado final ─────────────────────────────────────────────────────────


class ResultadoVuelo(BaseModel):
    """
    El resultado de emprender el vuelo: todo lo que ocurrió desde
    que el Plumífero recibió el mensaje hasta que entregó su respuesta.
    """

    estado: EstadoVuelo
    mensaje_final: str
    pasos: list[Paso] = Field(default_factory=list)
    tokens_usados: int = 0
    duracion_segundos: float = 0.0
    error: str | None = None

    @property
    def exitoso(self) -> bool:
        return self.estado == EstadoVuelo.FINALIZADO

    def __str__(self) -> str:
        estado_icono = "✅" if self.exitoso else "❌"
        return (
            f"{estado_icono} Vuelo {self.estado.value} | "
            f"{len(self.pasos)} pasos | "
            f"{self.tokens_usados} tokens | "
            f"{self.duracion_segundos:.2f}s\n"
            f"{self.mensaje_final}"
        )


# ─── LlamadaHerramienta ──────────────────────────────────────────────────────


class LlamadaHerramienta(BaseModel):
    """
    Representa la intención del LLM de invocar una Pluma.

    Cuando el LLM decide usar una herramienta, genera una LlamadaHerramienta
    que el motor de vuelo (vuelo.py) se encarga de ejecutar.
    """

    id: str = ""                           # ID único provisto por la API (OpenAI/Anthropic)
    nombre: str                            # Nombre de la Pluma a usar
    argumentos: dict[str, Any] = Field(default_factory=dict)
