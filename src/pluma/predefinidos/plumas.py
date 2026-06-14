"""
Plumas predefinidas: herramientas listas para usar sin configuración.

    "Don Pío las forjó al amanecer, antes de que el mundo despertara."

Cada Pluma aquí puede añadirse directamente a cualquier Plumífero:

    from pluma.predefinidos import pluma_buscar_web, pluma_python

    agente = Plumifero(proveedor=..., plumas=[pluma_buscar_web, pluma_python])
"""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime
from pathlib import Path

import httpx

from ..pluma import Pluma


# ─── Fecha y hora ──────────────────────────────────────────────────────────────


def _obtener_datetime(formato: str = "%Y-%m-%d %H:%M:%S") -> str:
    """
    Devuelve la fecha y hora actual del sistema.

    Args:
        formato: Formato strftime. Por defecto '%Y-%m-%d %H:%M:%S'.
    """
    return datetime.now().strftime(formato)


pluma_datetime = Pluma.crear(
    nombre="obtener_datetime",
    descripcion=(
        "Obtiene la fecha y hora actual del sistema. "
        "Útil para cualquier tarea que necesite saber qué día o qué hora es."
    ),
    funcion=_obtener_datetime,
)


# ─── Archivos: leer ───────────────────────────────────────────────────────────


def _leer_archivo(ruta: str) -> str:
    """
    Lee el contenido de un archivo de texto.

    Args:
        ruta: Ruta al archivo a leer (absoluta o relativa al directorio actual).
    """
    return Path(ruta).read_text(encoding="utf-8")


pluma_leer_archivo = Pluma.crear(
    nombre="leer_archivo",
    descripcion=(
        "Lee y devuelve el contenido completo de un archivo de texto. "
        "Falla si el archivo no existe o no puede leerse."
    ),
    funcion=_leer_archivo,
)


# ─── Archivos: escribir ───────────────────────────────────────────────────────


def _escribir_archivo(ruta: str, contenido: str) -> str:
    """
    Escribe contenido en un archivo, creando directorios intermedios si no existen.

    Args:
        ruta: Ruta donde guardar el archivo.
        contenido: Texto a escribir en el archivo.
    """
    p = Path(ruta)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(contenido, encoding="utf-8")
    return f"Archivo '{ruta}' guardado exitosamente ({len(contenido)} caracteres)."


pluma_escribir_archivo = Pluma.crear(
    nombre="escribir_archivo",
    descripcion=(
        "Escribe o sobreescribe un archivo de texto. "
        "Crea los directorios intermedios si no existen."
    ),
    funcion=_escribir_archivo,
)


# ─── Archivos: listar directorio ──────────────────────────────────────────────


def _listar_directorio(ruta: str = ".") -> str:
    """
    Lista los archivos y carpetas de un directorio.

    Args:
        ruta: Directorio a listar. Por defecto el directorio actual ('.').
    """
    p = Path(ruta)
    if not p.exists():
        return f"Error: el directorio '{ruta}' no existe."
    if not p.is_dir():
        return f"Error: '{ruta}' no es un directorio."

    entradas = sorted(p.iterdir(), key=lambda e: (e.is_file(), e.name))
    if not entradas:
        return f"El directorio '{ruta}' está vacío."

    lineas = [f"{'📄' if e.is_file() else '📁'} {e.name}" for e in entradas]
    return "\n".join(lineas)


pluma_listar_directorio = Pluma.crear(
    nombre="listar_directorio",
    descripcion=(
        "Lista los archivos y carpetas de un directorio. "
        "Usa '.' para el directorio de trabajo actual."
    ),
    funcion=_listar_directorio,
)


# ─── Shell ────────────────────────────────────────────────────────────────────


async def _ejecutar_shell(comando: str, directorio: str = ".") -> str:
    """
    Ejecuta un comando de shell y devuelve la salida combinada (stdout + stderr).

    Args:
        comando: Comando a ejecutar en el shell del sistema.
        directorio: Directorio de trabajo para el comando. Por defecto '.'.
    """
    proc = await asyncio.create_subprocess_shell(
        comando,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        cwd=directorio,
    )
    stdout, _ = await proc.communicate()
    salida = stdout.decode("utf-8", errors="replace").strip()

    if proc.returncode != 0:
        prefijo = f"[código de salida: {proc.returncode}]"
        return f"{prefijo}\n{salida}" if salida else prefijo

    return salida or "(comando ejecutado sin salida)"


pluma_shell = Pluma.crear(
    nombre="ejecutar_shell",
    descripcion=(
        "Ejecuta un comando de shell del sistema operativo y devuelve su salida. "
        "Combina stdout y stderr. Indica el código de salida si hay error."
    ),
    funcion=_ejecutar_shell,
)


# ─── Python sandbox ───────────────────────────────────────────────────────────


async def _ejecutar_python(codigo: str) -> str:
    """
    Ejecuta código Python en un subproceso aislado y devuelve el resultado.

    Args:
        codigo: Código Python a ejecutar. Usa print() para ver resultados.
    """
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-c", codigo,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    stdout, _ = await proc.communicate()
    salida = stdout.decode("utf-8", errors="replace").strip()

    if proc.returncode != 0:
        return f"[error]\n{salida}" if salida else "[error sin mensaje]"

    return salida or "(código ejecutado sin salida)"


pluma_python = Pluma.crear(
    nombre="ejecutar_python",
    descripcion=(
        "Ejecuta código Python en un subproceso aislado. "
        "Usa print() para ver resultados. Ideal para cálculos, transformaciones y scripts cortos."
    ),
    funcion=_ejecutar_python,
)


# ─── Búsqueda web (DuckDuckGo) ────────────────────────────────────────────────


async def _buscar_web(consulta: str, max_resultados: int = 5) -> str:
    """
    Busca información en la web usando DuckDuckGo (sin API key requerida).

    Args:
        consulta: Términos de búsqueda.
        max_resultados: Número máximo de temas relacionados a incluir en la respuesta.
    """
    params = {
        "q": consulta,
        "format": "json",
        "no_html": "1",
        "skip_disambig": "1",
        "no_redirect": "1",
    }
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as cliente:
        resp = await cliente.get("https://api.duckduckgo.com/", params=params)
        resp.raise_for_status()
        datos = resp.json()

    fragmentos: list[str] = []

    if datos.get("AbstractText"):
        encabezado = datos.get("Heading") or consulta
        fragmentos.append(f"**{encabezado}**")
        fragmentos.append(datos["AbstractText"])
        if datos.get("AbstractURL"):
            fragmentos.append(f"Fuente: {datos['AbstractURL']}")

    temas = [
        t for t in datos.get("RelatedTopics", [])
        if isinstance(t, dict) and t.get("Text")
    ]
    for tema in temas[:max_resultados]:
        linea = f"• {tema['Text']}"
        if tema.get("FirstURL"):
            linea += f"\n  {tema['FirstURL']}"
        fragmentos.append(linea)

    if not fragmentos:
        return f"No se encontraron resultados para: '{consulta}'."

    return "\n\n".join(fragmentos)


pluma_buscar_web = Pluma.crear(
    nombre="buscar_web",
    descripcion=(
        "Busca información actualizada en la web usando DuckDuckGo. "
        "No requiere API key. Devuelve resumen y temas relacionados."
    ),
    funcion=_buscar_web,
)
