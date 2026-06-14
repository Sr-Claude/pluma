"""
Clase base abstracta para todos los proveedores de LLM.

Todo proveedor que quiera integrarse con pluma debe implementar este contrato.
Es la interfaz que el motor de vuelo (vuelo.py) usa para hablar con los LLMs,
sin importar si son locales (Ollama) o en la nube (OpenAI, Anthropic).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, AsyncIterator

from ..tipos import LlamadaHerramienta


class RespuestaLLM:
    """
    Respuesta normalizada de cualquier proveedor.

    Independientemente de si el LLM respondió con texto, con tool calls
    o con ambos, esta clase unifica el formato para que el motor de vuelo
    no tenga que conocer las diferencias entre APIs.
    """

    __slots__ = ("contenido", "llamadas", "tokens_entrada", "tokens_salida")

    def __init__(
        self,
        contenido: str,
        llamadas: list[LlamadaHerramienta] | None = None,
        tokens_entrada: int = 0,
        tokens_salida: int = 0,
    ) -> None:
        self.contenido = contenido
        self.llamadas = llamadas or []
        self.tokens_entrada = tokens_entrada
        self.tokens_salida = tokens_salida

    @property
    def tokens_totales(self) -> int:
        return self.tokens_entrada + self.tokens_salida

    @property
    def quiere_usar_herramienta(self) -> bool:
        """True si el LLM pidió ejecutar al menos una herramienta."""
        return len(self.llamadas) > 0

    def __repr__(self) -> str:
        n_llamadas = len(self.llamadas)
        extracto = self.contenido[:60].replace("\n", " ")
        return (
            f"RespuestaLLM(contenido='{extracto}...', "
            f"llamadas={n_llamadas}, tokens={self.tokens_totales})"
        )


class Proveedor(ABC):
    """
    Contrato que debe cumplir todo proveedor de LLM en pluma.

    Subclasea esto para añadir soporte a cualquier proveedor:
    Cohere, Gemini, Mistral, un modelo local custom...
    """

    def __init__(self, modelo: str, **opciones: Any) -> None:
        self.modelo = modelo
        self.opciones = opciones

    @abstractmethod
    async def generar(
        self,
        mensajes: list[dict[str, str]],
        herramientas: list[dict[str, Any]] | None = None,
    ) -> RespuestaLLM:
        """
        Genera una respuesta completa (no streaming).

        Args:
            mensajes:     Lista de dicts {"role": ..., "content": ...}.
            herramientas: Lista de schemas de herramientas en formato OpenAI.

        Returns:
            RespuestaLLM normalizada con contenido, tool calls y tokens.
        """
        ...

    @abstractmethod
    async def generar_stream(
        self,
        mensajes: list[dict[str, str]],
    ) -> AsyncIterator[str]:
        """
        Genera respuesta en modo streaming, yield de chunks de texto.

        Args:
            mensajes: Lista de dicts {"role": ..., "content": ...}.

        Yields:
            Fragmentos de texto conforme los produce el LLM.
        """
        ...

    @abstractmethod
    def disponible(self) -> bool:
        """
        Comprueba si el proveedor está disponible (API key presente, servidor corriendo...).

        Returns:
            True si se puede usar, False si falta configuración.
        """
        ...

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(modelo='{self.modelo}')"

    def __str__(self) -> str:
        return repr(self)
