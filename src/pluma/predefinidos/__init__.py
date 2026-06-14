"""
Predefinidos: herramientas y agentes listos para usar desde el primer vuelo.

    from pluma.predefinidos import crear_plumita, pluma_buscar_web

Sin configuración, sin fricción — solo Plumíferos que vuelan.
"""

from .plumas import (
    pluma_buscar_web,
    pluma_datetime,
    pluma_escribir_archivo,
    pluma_leer_archivo,
    pluma_listar_directorio,
    pluma_python,
    pluma_shell,
)
from .plumiferos import (
    crear_don_pio,
    crear_madrugador,
    crear_plumita,
    crear_poeta,
)

__all__ = [
    # Plumas predefinidas
    "pluma_datetime",
    "pluma_leer_archivo",
    "pluma_escribir_archivo",
    "pluma_listar_directorio",
    "pluma_shell",
    "pluma_python",
    "pluma_buscar_web",
    # Fábricas de Plumíferos
    "crear_plumita",
    "crear_don_pio",
    "crear_poeta",
    "crear_madrugador",
]
