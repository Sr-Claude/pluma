"""
CLI de pluma — interfaz de línea de comandos para el framework.

    pluma conversar     — chat interactivo con Plumita
    pluma revisar       — revisión de código con Don Pío
    pluma volar         — tarea ReAct con El Madrugador
    pluma crear         — wizard para crear un Manuscrito
    pluma lista-plumas  — muestra plumas predefinidas disponibles

Uso rápido:

    pluma conversar --proveedor ollama --modelo llama3.2
    pluma revisar mi_codigo.py
    pluma volar "lista los archivos .py del directorio actual"
    pluma lista-plumas
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

app = typer.Typer(
    name="pluma",
    help="🐓 pluma — Un micro-framework para agentes de IA.\n\nEscribe código que escribe código.",
    add_completion=False,
    no_args_is_help=True,
)

console = Console()
err = Console(stderr=True)

_MODELOS_DEFAULT: dict[str, str] = {
    "ollama": "llama3.2",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-haiku-4-5-20251001",
}


# ─── Helpers internos ─────────────────────────────────────────────────────────


def _crear_proveedor(nombre: str, modelo: str | None):
    """Instancia el proveedor LLM seleccionado, con manejo amigable de errores."""
    mod = modelo or _MODELOS_DEFAULT.get(nombre, "llama3.2")
    try:
        match nombre:
            case "ollama":
                from .proveedores.ollama import ProveedorOllama
                return ProveedorOllama(modelo=mod)
            case "openai":
                from .proveedores.openai import ProveedorOpenAI
                return ProveedorOpenAI(modelo=mod)
            case "anthropic":
                from .proveedores.anthropic import ProveedorAnthropic
                return ProveedorAnthropic(modelo=mod)
            case _:
                err.print(
                    f"[red]Proveedor desconocido: '{nombre}'.[/red]\n"
                    "[dim]Opciones: ollama, openai, anthropic[/dim]"
                )
                raise typer.Exit(1)
    except ImportError as exc:
        err.print(f"[red]Error al cargar proveedor '{nombre}': {exc}[/red]")
        err.print(f"[dim]Instala con: pip install 'pluma[{nombre}]'[/dim]")
        raise typer.Exit(1)


def _cabecera(titulo: str, subtitulo: str, color: str = "cyan") -> None:
    console.print(Panel(
        f"[bold]{subtitulo}[/bold]",
        title=titulo,
        border_style=color,
    ))


# ─── lista-plumas ─────────────────────────────────────────────────────────────


@app.command("lista-plumas")
def lista_plumas() -> None:
    """Lista todas las plumas predefinidas disponibles."""
    from .predefinidos.plumas import (
        pluma_buscar_web,
        pluma_datetime,
        pluma_escribir_archivo,
        pluma_leer_archivo,
        pluma_listar_directorio,
        pluma_python,
        pluma_shell,
    )

    plumas = [
        pluma_datetime,
        pluma_leer_archivo,
        pluma_escribir_archivo,
        pluma_listar_directorio,
        pluma_shell,
        pluma_python,
        pluma_buscar_web,
    ]

    tabla = Table(
        title="🪶 Plumas Predefinidas",
        show_header=True,
        header_style="bold cyan",
        show_lines=True,
    )
    tabla.add_column("Nombre LLM", style="bold green", no_wrap=True)
    tabla.add_column("Tipo", justify="center", width=8)
    tabla.add_column("Descripción")

    for p in plumas:
        tipo = "⚡ async" if p.es_async else "  sync"
        tabla.add_row(p.nombre, tipo, p.descripcion)

    console.print()
    console.print(tabla)
    console.print(
        f"\n[dim]Total: {len(plumas)} plumas. "
        "Importa con [bold]from pluma.predefinidos import pluma_...[/bold][/dim]"
    )


# ─── conversar ────────────────────────────────────────────────────────────────


@app.command()
def conversar(
    proveedor: str = typer.Option(
        "ollama", "--proveedor", "-p",
        help="Proveedor LLM: ollama (por defecto), openai, anthropic",
    ),
    modelo: Optional[str] = typer.Option(
        None, "--modelo", "-m",
        help="Modelo a usar (por defecto según proveedor)",
    ),
    con_herramientas: bool = typer.Option(
        False, "--con-herramientas", "-h",
        help="Añadir herramientas de shell, Python y sistema de archivos",
    ),
) -> None:
    """Chat interactivo con Plumita. Escribe 'salir' para terminar."""
    from .predefinidos import crear_plumita
    from .predefinidos.plumas import (
        pluma_listar_directorio,
        pluma_python,
        pluma_shell,
    )

    prov = _crear_proveedor(proveedor, modelo)
    agente = crear_plumita(prov)

    if con_herramientas:
        agente.emplumar(pluma_shell).emplumar(pluma_python).emplumar(pluma_listar_directorio)

    mod_efectivo = modelo or _MODELOS_DEFAULT.get(proveedor, "?")
    _cabecera(
        "🐓 pluma conversar",
        f"{agente.nombre} · {proveedor}:{mod_efectivo}\n"
        f"[dim]Escribe 'salir' o Ctrl+C para terminar.[/dim]",
    )

    async def _ciclo() -> None:
        while True:
            try:
                console.print("\n[bold cyan]Tú:[/bold cyan] ", end="")
                mensaje = input()
            except (KeyboardInterrupt, EOFError):
                break

            if mensaje.lower().strip() in ("salir", "exit", "quit", "q", ""):
                if mensaje.lower().strip() in ("salir", "exit", "quit", "q"):
                    break
                continue

            console.print(f"\n[bold green]{agente.nombre}:[/bold green] ", end="")
            try:
                async for chunk in agente.dictar(mensaje):
                    sys.stdout.write(chunk)
                    sys.stdout.flush()
                console.print()
            except Exception as exc:
                console.print(f"\n[red]Error: {exc}[/red]")

    asyncio.run(_ciclo())
    console.print("\n[dim]🐓 ¡Hasta el próximo amanecer![/dim]")


# ─── revisar ─────────────────────────────────────────────────────────────────


@app.command()
def revisar(
    archivo: Path = typer.Argument(..., help="Archivo de código a revisar"),
    proveedor: str = typer.Option(
        "ollama", "--proveedor", "-p",
        help="Proveedor LLM",
    ),
    modelo: Optional[str] = typer.Option(None, "--modelo", "-m", help="Modelo"),
) -> None:
    """Revisa un archivo de código con Don Pío, el gallo más exigente del gallinero."""
    from .predefinidos import crear_don_pio

    if not archivo.exists():
        err.print(f"[red]Archivo no encontrado: {archivo}[/red]")
        raise typer.Exit(1)

    try:
        codigo = archivo.read_text(encoding="utf-8")
    except Exception as exc:
        err.print(f"[red]No se puede leer '{archivo}': {exc}[/red]")
        raise typer.Exit(1)

    lineas = len(codigo.splitlines())
    _cabecera(
        "🧐 Don Pío en acción",
        f"Revisando [bold]{archivo.name}[/bold] ({lineas} líneas, {len(codigo)} chars)",
        color="yellow",
    )

    prov = _crear_proveedor(proveedor, modelo)
    don_pio = crear_don_pio(prov)

    tarea = (
        f"Revisa el siguiente código del archivo `{archivo.name}`:\n\n"
        f"```\n{codigo}\n```\n\n"
        "Proporciona una revisión detallada. Estructura tu respuesta en: "
        "🐛 Bugs, ⚠️ Advertencias, 💡 Sugerencias. "
        "Si el código está bien, dilo sin rodeos."
    )

    with console.status("[bold yellow]Don Pío leyendo el código...[/bold yellow]"):
        resultado = asyncio.run(don_pio.volar(tarea))

    if resultado.exitoso:
        console.print()
        console.print(Panel(
            Markdown(resultado.mensaje_final),
            title="📋 Revisión de Don Pío",
            border_style="yellow",
        ))
        console.print(
            f"[dim]Tokens: {resultado.tokens_usados} | "
            f"{resultado.duracion_segundos:.1f}s[/dim]"
        )
    else:
        err.print(f"[red]Error en la revisión: {resultado.error}[/red]")
        raise typer.Exit(1)


# ─── volar ───────────────────────────────────────────────────────────────────


@app.command()
def volar(
    tarea: str = typer.Argument(..., help="Tarea a ejecutar con herramientas (ReAct)"),
    proveedor: str = typer.Option(
        "ollama", "--proveedor", "-p",
        help="Proveedor LLM",
    ),
    modelo: Optional[str] = typer.Option(None, "--modelo", "-m", help="Modelo"),
    verbose: bool = typer.Option(
        False, "--verbose", "-v",
        help="Mostrar cada paso del ciclo ReAct",
    ),
) -> None:
    """Ejecuta una tarea con El Madrugador usando herramientas (ciclo ReAct)."""
    from .predefinidos import crear_madrugador

    _cabecera(
        "🌅 El Madrugador en vuelo",
        tarea,
        color="green",
    )

    prov = _crear_proveedor(proveedor, modelo)
    agente = crear_madrugador(prov)

    with console.status("[bold green]Pensando y actuando...[/bold green]"):
        resultado = asyncio.run(agente.volar(tarea))

    if verbose and resultado.pasos:
        console.print("\n[bold]Pasos del vuelo:[/bold]")
        for paso in resultado.pasos:
            if paso.accion:
                args_str = str(paso.argumentos)
                if len(args_str) > 60:
                    args_str = args_str[:60] + "..."
                console.print(f"  [dim cyan]→ {paso.accion}({args_str})[/dim cyan]")
            if paso.observacion:
                obs = paso.observacion
                if len(obs) > 100:
                    obs = obs[:100] + "..."
                console.print(f"  [dim]← {obs}[/dim]")

    if resultado.exitoso:
        console.print()
        console.print(Panel(
            Markdown(resultado.mensaje_final),
            title="✅ Resultado",
            border_style="green",
        ))
        console.print(
            f"[dim]Pasos: {len(resultado.pasos)} | "
            f"Tokens: {resultado.tokens_usados} | "
            f"{resultado.duracion_segundos:.1f}s[/dim]"
        )
    else:
        err.print(f"[red]Error durante el vuelo: {resultado.error}[/red]")
        raise typer.Exit(1)


# ─── crear ────────────────────────────────────────────────────────────────────


@app.command()
def crear(
    guardar: Optional[Path] = typer.Option(
        None, "--guardar", "-g",
        help="Ruta .json donde guardar el Manuscrito directamente",
    ),
) -> None:
    """Asistente interactivo para crear un Manuscrito personalizado."""
    from .manuscrito import Manuscrito

    console.print(Panel(
        "Vamos a crear el [bold cyan]Manuscrito[/bold cyan] de tu próximo Plumífero.\n"
        "El Manuscrito define su alma: nombre, propósito y personalidad.\n\n"
        "[dim]Presiona Enter para usar el valor por defecto (entre paréntesis).[/dim]",
        title="📜 Crear Manuscrito",
        border_style="cyan",
    ))
    console.print()

    nombre = typer.prompt("¿Cómo se llama tu Plumífero?")
    proposito = typer.prompt("¿Cuál es su propósito?")
    personalidad = typer.prompt("¿Cómo es su personalidad?")
    tono = typer.prompt("¿Cuál es su tono?", default="profesional pero cálido")
    idioma = typer.prompt("¿En qué idioma habla?", default="español")

    manuscrito = Manuscrito(
        nombre=nombre,
        proposito=proposito,
        personalidad=personalidad,
        tono=tono,
        idioma=idioma,
    )

    console.print("\n[bold cyan]Prompt de sistema generado:[/bold cyan]")
    console.print(Panel(
        manuscrito.a_prompt_sistema(),
        border_style="dim",
    ))

    ruta_final: Path | None = guardar

    if ruta_final is None and typer.confirm("\n¿Guardar el Manuscrito en disco?", default=True):
        nombre_archivo = nombre.lower().replace(" ", "_") + ".json"
        ruta_str = typer.prompt("Ruta del archivo", default=nombre_archivo)
        ruta_final = Path(ruta_str)

    if ruta_final:
        manuscrito.guardar(ruta_final)
        console.print(f"\n✅ Manuscrito guardado en [bold]{ruta_final}[/bold]")
        console.print(
            f"[dim]Carga con: [bold]Manuscrito.cargar('{ruta_final}')[/bold][/dim]"
        )

    console.print(
        f"\n[dim]Úsalo con: "
        f"[bold]Plumifero(proveedor=..., manuscrito=Manuscrito.cargar(...))[/bold][/dim]"
    )


# ─── Entry point ─────────────────────────────────────────────────────────────


def main() -> None:
    app()


if __name__ == "__main__":
    main()
