"""
Plumíferos predefinidos: agentes listos para volar desde el primer momento.

    "Don Pío los creó para que nadie tenga que empezar desde cero."

Cada función fábrica devuelve un Plumifero completamente configurado:
personalidad, herramientas y memoria — todo incluido.

    from pluma.predefinidos import crear_plumita
    from pluma.proveedores import ProveedorOllama

    plumita = crear_plumita(ProveedorOllama())
    respuesta = await plumita.dialogar("¿Cómo centro un div en CSS?")
"""

from __future__ import annotations

from typing import Any

from ..manuscrito import (
    MANUSCRITO_ASISTENTE,
    MANUSCRITO_MADRUGADOR,
    MANUSCRITO_POETA,
    MANUSCRITO_REVISOR,
)
from ..plumifero import Plumifero
from ..proveedores.base import Proveedor
from .plumas import (
    pluma_buscar_web,
    pluma_datetime,
    pluma_escribir_archivo,
    pluma_leer_archivo,
    pluma_listar_directorio,
    pluma_python,
    pluma_shell,
)


def crear_plumita(proveedor: Proveedor, **kwargs: Any) -> Plumifero:
    """
    Crea a Plumita: asistente de desarrollo amigable y versátil.

    Herramientas incluidas: búsqueda web, datetime, lectura de archivos.

    Args:
        proveedor: Proveedor LLM a usar (Ollama, OpenAI, Anthropic...).
        **kwargs: Parámetros adicionales para Plumifero (nombre, max_pasos, tintero...).

    Returns:
        Plumifero configurado como Plumita.
    """
    return Plumifero(
        proveedor=proveedor,
        manuscrito=MANUSCRITO_ASISTENTE,
        plumas=[pluma_buscar_web, pluma_datetime, pluma_leer_archivo],
        **kwargs,
    )


def crear_don_pio(proveedor: Proveedor, **kwargs: Any) -> Plumifero:
    """
    Crea a Don Pío: revisor de código experto y exigente.

    Herramientas incluidas: lectura de archivos, listar directorios.

    Args:
        proveedor: Proveedor LLM a usar.
        **kwargs: Parámetros adicionales para Plumifero.

    Returns:
        Plumifero configurado como Don Pío.
    """
    return Plumifero(
        proveedor=proveedor,
        manuscrito=MANUSCRITO_REVISOR,
        plumas=[pluma_leer_archivo, pluma_listar_directorio],
        **kwargs,
    )


def crear_poeta(proveedor: Proveedor, **kwargs: Any) -> Plumifero:
    """
    Crea a La Pluma Lírica: poeta que escribe sobre código y tecnología.

    Herramientas incluidas: búsqueda web, datetime.

    Args:
        proveedor: Proveedor LLM a usar.
        **kwargs: Parámetros adicionales para Plumifero.

    Returns:
        Plumifero configurado como La Pluma Lírica.
    """
    return Plumifero(
        proveedor=proveedor,
        manuscrito=MANUSCRITO_POETA,
        plumas=[pluma_buscar_web, pluma_datetime],
        **kwargs,
    )


def crear_madrugador(proveedor: Proveedor, **kwargs: Any) -> Plumifero:
    """
    Crea a El Madrugador: automatizador que ejecuta scripts y gestiona archivos.

    Herramientas incluidas: shell, Python, archivos (leer/escribir/listar), datetime.

    Args:
        proveedor: Proveedor LLM a usar.
        **kwargs: Parámetros adicionales para Plumifero.

    Returns:
        Plumifero configurado como El Madrugador.
    """
    return Plumifero(
        proveedor=proveedor,
        manuscrito=MANUSCRITO_MADRUGADOR,
        plumas=[
            pluma_shell,
            pluma_python,
            pluma_leer_archivo,
            pluma_escribir_archivo,
            pluma_listar_directorio,
            pluma_datetime,
        ],
        **kwargs,
    )
