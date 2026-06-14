"""
Proveedores de LLM para pluma.

Factory function `crear_proveedor` para instanciar el proveedor correcto
sin necesidad de importar el módulo específico.
"""

from __future__ import annotations

from typing import Any

from .base import Proveedor, RespuestaLLM


def crear_proveedor(tipo: str, modelo: str | None = None, **opciones: Any) -> Proveedor:
    """
    Crea e instancia el proveedor adecuado por nombre.

    Args:
        tipo:    "ollama" | "openai" | "anthropic"
        modelo:  Nombre del modelo. Si None, usa el modelo por defecto del proveedor.
        **opciones: Opciones adicionales (api_key, timeout, url_base, etc.)

    Returns:
        Instancia de Proveedor lista para usar.

    Raises:
        ValueError: Si el tipo de proveedor no es reconocido.

    Ejemplo:

        proveedor = crear_proveedor("ollama", modelo="llama3.2")
        proveedor = crear_proveedor("openai", modelo="gpt-4o-mini", api_key="sk-...")
        proveedor = crear_proveedor("anthropic")
    """
    tipo = tipo.lower().strip()

    if tipo == "ollama":
        from .ollama import ProveedorOllama
        return ProveedorOllama(modelo=modelo or "llama3.2", **opciones)

    if tipo in ("openai", "open_ai", "gpt"):
        from .openai import ProveedorOpenAI
        return ProveedorOpenAI(modelo=modelo or "gpt-4o-mini", **opciones)

    if tipo in ("anthropic", "claude"):
        from .anthropic import ProveedorAnthropic
        return ProveedorAnthropic(modelo=modelo or "claude-haiku-4-5-20251001", **opciones)

    proveedores_disponibles = ["ollama", "openai", "anthropic"]
    raise ValueError(
        f"Proveedor desconocido: '{tipo}'. "
        f"Disponibles: {proveedores_disponibles}"
    )


__all__ = [
    "Proveedor",
    "RespuestaLLM",
    "crear_proveedor",
]
