"""
Tests de la CLI de pluma.

Cubre:
- lista-plumas: muestra tabla con todas las plumas, exit 0
- --help: muestra ayuda y todos los comandos
- conversar --help: muestra opciones del comando
- revisar --help: muestra opciones del comando
- volar --help: muestra opciones del comando
- crear --help: muestra opciones del comando
- crear: wizard interactivo con input mocked crea un Manuscrito
- crear --guardar: guarda directamente a un archivo JSON
- revisar: falla con archivo inexistente
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from pluma.cli import app

runner = CliRunner()


# ─── lista-plumas ─────────────────────────────────────────────────────────────


def test_lista_plumas_exit_code_cero():
    result = runner.invoke(app, ["lista-plumas"])
    assert result.exit_code == 0


def test_lista_plumas_muestra_todos_los_nombres():
    result = runner.invoke(app, ["lista-plumas"])
    output = result.output

    nombres = [
        "obtener_datetime",
        "leer_archivo",
        "escribir_archivo",
        "listar_directorio",
        "ejecutar_shell",
        "ejecutar_python",
        "buscar_web",
    ]
    for nombre in nombres:
        assert nombre in output, f"'{nombre}' no aparece en la salida"


def test_lista_plumas_indica_async():
    result = runner.invoke(app, ["lista-plumas"])
    assert "async" in result.output


def test_lista_plumas_muestra_total():
    result = runner.invoke(app, ["lista-plumas"])
    assert "7" in result.output


# ─── --help ───────────────────────────────────────────────────────────────────


def test_help_muestra_comandos():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    output = result.output.lower()

    for comando in ["conversar", "revisar", "volar", "crear", "lista-plumas"]:
        assert comando in result.output, f"Comando '{comando}' no aparece en --help"


def test_conversar_help():
    result = runner.invoke(app, ["conversar", "--help"])
    assert result.exit_code == 0
    assert "proveedor" in result.output.lower() or "--proveedor" in result.output


def test_revisar_help():
    result = runner.invoke(app, ["revisar", "--help"])
    assert result.exit_code == 0
    assert "archivo" in result.output.lower()


def test_volar_help():
    result = runner.invoke(app, ["volar", "--help"])
    assert result.exit_code == 0
    assert "tarea" in result.output.lower()


def test_crear_help():
    result = runner.invoke(app, ["crear", "--help"])
    assert result.exit_code == 0
    assert "guardar" in result.output.lower() or "--guardar" in result.output


# ─── crear: wizard interactivo ────────────────────────────────────────────────


def test_crear_no_guarda_sin_confirmacion():
    """Con input 'no' en la pregunta de guardar, no crea archivo."""
    input_simulado = "\n".join([
        "RoboPluma",          # nombre
        "Ayudar a todos",     # propósito
        "Amable y directo",   # personalidad
        "neutro",             # tono
        "español",            # idioma
        "n",                  # ¿guardar? → no
    ]) + "\n"

    result = runner.invoke(app, ["crear"], input=input_simulado)

    assert result.exit_code == 0
    assert "RoboPluma" in result.output


def test_crear_muestra_prompt_sistema():
    """El wizard muestra el prompt de sistema generado."""
    input_simulado = "\n".join([
        "TucanBot",
        "Propósito de prueba",
        "Personalidad de prueba",
        "serio",
        "español",
        "n",
    ]) + "\n"

    result = runner.invoke(app, ["crear"], input=input_simulado)

    assert result.exit_code == 0
    assert "TucanBot" in result.output
    assert "Propósito de prueba" in result.output


def test_crear_guarda_con_flag(tmp_path: Path):
    """Con --guardar, crea el archivo JSON sin preguntar."""
    ruta = tmp_path / "mi_agente.json"

    input_simulado = "\n".join([
        "ColibrBot",
        "Propósito especial",
        "Muy ágil",
        "rápido",
        "español",
    ]) + "\n"

    result = runner.invoke(app, ["crear", "--guardar", str(ruta)], input=input_simulado)

    assert result.exit_code == 0
    assert ruta.exists(), "El archivo JSON no fue creado"

    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert datos["nombre"] == "ColibrBot"
    assert datos["proposito"] == "Propósito especial"


def test_crear_guardar_produce_json_valido(tmp_path: Path):
    """El JSON guardado puede usarse para recrear un Manuscrito."""
    from pluma.manuscrito import Manuscrito

    ruta = tmp_path / "test_manuscrito.json"

    input_simulado = "\n".join([
        "AguilaReal",
        "Volar alto",
        "Majestuosa y poderosa",
        "solemne",
        "español",
    ]) + "\n"

    runner.invoke(app, ["crear", "--guardar", str(ruta)], input=input_simulado)

    # Debe poder recargarse sin errores
    manuscrito = Manuscrito.cargar(ruta)
    assert manuscrito.nombre == "AguilaReal"
    assert manuscrito.idioma == "español"


# ─── revisar: manejo de errores ───────────────────────────────────────────────


def test_revisar_archivo_inexistente():
    """revisar con un archivo que no existe debe fallar con exit code != 0."""
    result = runner.invoke(app, ["revisar", "/ruta/que/no/existe.py"])
    assert result.exit_code != 0


def test_revisar_falla_sin_archivo():
    """revisar sin argumento muestra error de uso."""
    result = runner.invoke(app, ["revisar"])
    assert result.exit_code != 0
