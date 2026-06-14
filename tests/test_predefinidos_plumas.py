"""
Tests de plumas predefinidas.

Cubre:
- Estructura: todas son Pluma, tienen nombre y descripción válidos
- pluma_datetime: formato por defecto y personalizado
- pluma_leer_archivo: lee contenido, falla con inexistente
- pluma_escribir_archivo: crea archivo, crea directorios intermedios, sobreescribe
- pluma_listar_directorio: lista, vacío, inexistente
- pluma_shell: ejecuta comando, captura errores, es async
- pluma_python: ejecuta código, captura errores, es async
- pluma_buscar_web: resultados mocked, sin resultados, es async
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from pluma.pluma import Pluma
from pluma.predefinidos.plumas import (
    pluma_buscar_web,
    pluma_datetime,
    pluma_escribir_archivo,
    pluma_leer_archivo,
    pluma_listar_directorio,
    pluma_python,
    pluma_shell,
)

_TODAS = [
    pluma_datetime,
    pluma_leer_archivo,
    pluma_escribir_archivo,
    pluma_listar_directorio,
    pluma_shell,
    pluma_python,
    pluma_buscar_web,
]


# ─── Estructura ───────────────────────────────────────────────────────────────


def test_todas_son_instancias_de_pluma():
    for p in _TODAS:
        assert isinstance(p, Pluma), f"{p} no es Pluma"


def test_todas_tienen_nombre_no_vacio():
    for p in _TODAS:
        assert p.nombre.strip(), f"{p} tiene nombre vacío"


def test_todas_tienen_descripcion_util():
    for p in _TODAS:
        assert len(p.descripcion) > 10, f"{p} tiene descripción demasiado corta"


def test_todas_generan_esquema_llm_valido():
    for p in _TODAS:
        schema = p.a_esquema_llm()
        assert "name" in schema
        assert "description" in schema
        assert "parameters" in schema
        assert schema["name"] == p.nombre


def test_nombres_correctos():
    assert pluma_datetime.nombre == "obtener_datetime"
    assert pluma_leer_archivo.nombre == "leer_archivo"
    assert pluma_escribir_archivo.nombre == "escribir_archivo"
    assert pluma_listar_directorio.nombre == "listar_directorio"
    assert pluma_shell.nombre == "ejecutar_shell"
    assert pluma_python.nombre == "ejecutar_python"
    assert pluma_buscar_web.nombre == "buscar_web"


# ─── pluma_datetime ───────────────────────────────────────────────────────────


async def test_datetime_devuelve_string():
    resultado = await pluma_datetime.ejecutar_async()
    assert isinstance(resultado, str)
    assert len(resultado) > 0


async def test_datetime_formato_por_defecto_tiene_19_chars():
    resultado = await pluma_datetime.ejecutar_async()
    assert len(resultado) == 19
    assert resultado[4] == "-"
    assert resultado[7] == "-"


async def test_datetime_formato_solo_anio():
    resultado = await pluma_datetime.ejecutar_async(formato="%Y")
    assert len(resultado) == 4
    assert resultado.isdigit()


def test_datetime_no_es_async():
    assert pluma_datetime.es_async is False


# ─── pluma_leer_archivo ───────────────────────────────────────────────────────


async def test_leer_archivo_existente(tmp_path: Path):
    archivo = tmp_path / "nota.txt"
    archivo.write_text("Hola, pluma!", encoding="utf-8")

    resultado = await pluma_leer_archivo.ejecutar_async(ruta=str(archivo))

    assert resultado == "Hola, pluma!"


async def test_leer_archivo_utf8(tmp_path: Path):
    archivo = tmp_path / "unicode.txt"
    archivo.write_text("áéíóú ñ 🐓", encoding="utf-8")

    resultado = await pluma_leer_archivo.ejecutar_async(ruta=str(archivo))

    assert "🐓" in resultado


async def test_leer_archivo_inexistente_lanza_excepcion(tmp_path: Path):
    with pytest.raises(Exception):
        await pluma_leer_archivo.ejecutar_async(ruta=str(tmp_path / "no_existe.txt"))


def test_leer_archivo_ruta_es_requerida():
    schema = pluma_leer_archivo.a_esquema_llm()
    assert "ruta" in schema["parameters"]["required"]


# ─── pluma_escribir_archivo ───────────────────────────────────────────────────


async def test_escribir_archivo_crea_archivo(tmp_path: Path):
    ruta = tmp_path / "salida.txt"

    await pluma_escribir_archivo.ejecutar_async(ruta=str(ruta), contenido="pluma rocks")

    assert ruta.read_text(encoding="utf-8") == "pluma rocks"


async def test_escribir_archivo_devuelve_confirmacion(tmp_path: Path):
    ruta = str(tmp_path / "conf.txt")

    resultado = await pluma_escribir_archivo.ejecutar_async(ruta=ruta, contenido="ok")

    assert isinstance(resultado, str)
    assert len(resultado) > 0


async def test_escribir_archivo_crea_directorios_intermedios(tmp_path: Path):
    ruta = tmp_path / "a" / "b" / "c" / "archivo.txt"

    await pluma_escribir_archivo.ejecutar_async(ruta=str(ruta), contenido="profundo")

    assert ruta.exists()
    assert ruta.read_text(encoding="utf-8") == "profundo"


async def test_escribir_archivo_sobreescribe(tmp_path: Path):
    ruta = str(tmp_path / "v.txt")
    await pluma_escribir_archivo.ejecutar_async(ruta=ruta, contenido="v1")
    await pluma_escribir_archivo.ejecutar_async(ruta=ruta, contenido="v2")

    assert Path(ruta).read_text(encoding="utf-8") == "v2"


def test_escribir_archivo_parametros_requeridos():
    schema = pluma_escribir_archivo.a_esquema_llm()
    requeridos = schema["parameters"]["required"]
    assert "ruta" in requeridos
    assert "contenido" in requeridos


# ─── pluma_listar_directorio ──────────────────────────────────────────────────


async def test_listar_directorio_muestra_archivos(tmp_path: Path):
    (tmp_path / "archivo.txt").write_text("x")

    resultado = await pluma_listar_directorio.ejecutar_async(ruta=str(tmp_path))

    assert "archivo.txt" in resultado


async def test_listar_directorio_muestra_subdirectorios(tmp_path: Path):
    (tmp_path / "subcarpeta").mkdir()

    resultado = await pluma_listar_directorio.ejecutar_async(ruta=str(tmp_path))

    assert "subcarpeta" in resultado


async def test_listar_directorio_vacio(tmp_path: Path):
    vacio = tmp_path / "vacio"
    vacio.mkdir()

    resultado = await pluma_listar_directorio.ejecutar_async(ruta=str(vacio))

    assert "vacío" in resultado


async def test_listar_directorio_inexistente(tmp_path: Path):
    resultado = await pluma_listar_directorio.ejecutar_async(
        ruta=str(tmp_path / "no_existe")
    )

    assert "no existe" in resultado or "Error" in resultado


def test_listar_directorio_ruta_tiene_default():
    schema = pluma_listar_directorio.a_esquema_llm()
    assert "ruta" not in schema["parameters"].get("required", [])


# ─── pluma_shell ─────────────────────────────────────────────────────────────


async def test_shell_ejecuta_y_devuelve_salida():
    resultado = await pluma_shell.ejecutar_async(
        comando=f'"{sys.executable}" -c "print(42)"'
    )
    assert "42" in resultado


async def test_shell_captura_codigo_error():
    resultado = await pluma_shell.ejecutar_async(
        comando=f'"{sys.executable}" -c "import sys; sys.exit(1)"'
    )
    assert "código de salida" in resultado or "1" in resultado


async def test_shell_es_async():
    assert pluma_shell.es_async is True


def test_shell_comando_es_requerido():
    schema = pluma_shell.a_esquema_llm()
    assert "comando" in schema["parameters"]["required"]


# ─── pluma_python ─────────────────────────────────────────────────────────────


async def test_python_ejecuta_codigo_simple():
    resultado = await pluma_python.ejecutar_async(codigo="print(2 + 2)")
    assert "4" in resultado


async def test_python_ejecuta_importaciones():
    resultado = await pluma_python.ejecutar_async(
        codigo="import math; print(int(math.sqrt(144)))"
    )
    assert "12" in resultado


async def test_python_captura_error_sintaxis():
    resultado = await pluma_python.ejecutar_async(codigo="def broken(:")
    assert "[error]" in resultado


async def test_python_captura_error_ejecucion():
    resultado = await pluma_python.ejecutar_async(
        codigo="raise ValueError('boom predefinido')"
    )
    assert "[error]" in resultado or "boom predefinido" in resultado


async def test_python_codigo_sin_salida():
    resultado = await pluma_python.ejecutar_async(codigo="x = 1 + 1")
    assert "sin salida" in resultado


async def test_python_es_async():
    assert pluma_python.es_async is True


def test_python_codigo_es_requerido():
    schema = pluma_python.a_esquema_llm()
    assert "codigo" in schema["parameters"]["required"]


# ─── pluma_buscar_web (mocked) ────────────────────────────────────────────────


def _mock_cliente_httpx(datos: dict) -> MagicMock:
    mock_resp = MagicMock()
    mock_resp.json.return_value = datos
    mock_resp.raise_for_status = MagicMock()

    mock_cliente = AsyncMock()
    mock_cliente.get = AsyncMock(return_value=mock_resp)
    mock_cliente.__aenter__ = AsyncMock(return_value=mock_cliente)
    mock_cliente.__aexit__ = AsyncMock(return_value=False)
    return mock_cliente


async def test_buscar_web_devuelve_abstract():
    datos = {
        "Heading": "Python",
        "AbstractText": "Python es un lenguaje de alto nivel.",
        "AbstractURL": "https://python.org",
        "RelatedTopics": [],
    }
    with patch("pluma.predefinidos.plumas.httpx.AsyncClient", return_value=_mock_cliente_httpx(datos)):
        resultado = await pluma_buscar_web.ejecutar_async(consulta="Python")

    assert "Python" in resultado
    assert "lenguaje de alto nivel" in resultado


async def test_buscar_web_incluye_temas_relacionados():
    datos = {
        "AbstractText": "",
        "RelatedTopics": [
            {"Text": "Guido van Rossum inventó Python.", "FirstURL": "https://ejemplo.com/1"},
            {"Text": "Python 3.12 tiene mejoras.", "FirstURL": "https://ejemplo.com/2"},
        ],
    }
    with patch("pluma.predefinidos.plumas.httpx.AsyncClient", return_value=_mock_cliente_httpx(datos)):
        resultado = await pluma_buscar_web.ejecutar_async(consulta="Python", max_resultados=2)

    assert "Guido" in resultado
    assert "Python 3.12" in resultado


async def test_buscar_web_sin_resultados():
    datos = {"AbstractText": "", "RelatedTopics": []}
    with patch("pluma.predefinidos.plumas.httpx.AsyncClient", return_value=_mock_cliente_httpx(datos)):
        resultado = await pluma_buscar_web.ejecutar_async(consulta="xyzabcdef123notfound")

    assert "No se encontraron" in resultado


async def test_buscar_web_respeta_max_resultados():
    datos = {
        "AbstractText": "",
        "RelatedTopics": [
            {"Text": f"Tema {i}.", "FirstURL": f"https://ejemplo.com/{i}"}
            for i in range(10)
        ],
    }
    with patch("pluma.predefinidos.plumas.httpx.AsyncClient", return_value=_mock_cliente_httpx(datos)):
        resultado = await pluma_buscar_web.ejecutar_async(consulta="test", max_resultados=3)

    # Solo 3 temas → Tema 0, Tema 1, Tema 2 presentes; Tema 3 no
    assert "Tema 0" in resultado
    assert "Tema 2" in resultado
    assert "Tema 3" not in resultado


async def test_buscar_web_es_async():
    assert pluma_buscar_web.es_async is True


def test_buscar_web_consulta_es_requerida():
    schema = pluma_buscar_web.a_esquema_llm()
    assert "consulta" in schema["parameters"]["required"]
