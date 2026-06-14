"""Tests del Sprint 1: sistema de Plumas (herramientas)."""

from __future__ import annotations

import pytest

from pluma.pluma import Pluma, _tipo_a_json


# ─── Helpers ─────────────────────────────────────────────────────────────────

def sumar(a: int, b: int) -> int:
    """Suma dos números enteros.

    Args:
        a: Primer sumando.
        b: Segundo sumando.
    """
    return a + b


def saludar(nombre: str, formal: bool = False) -> str:
    return f"Buenos días, {nombre}." if formal else f"¡Hola, {nombre}!"


async def buscar_async(query: str) -> str:
    """Busca información en internet.

    Args:
        query: Término de búsqueda.
    """
    return f"Resultados para: {query}"


def sin_tipos(x, y):
    return x + y


# ─── _tipo_a_json ─────────────────────────────────────────────────────────────


class TestTipoAJson:
    def test_string(self):
        assert _tipo_a_json(str) == "string"

    def test_int(self):
        assert _tipo_a_json(int) == "integer"

    def test_float(self):
        assert _tipo_a_json(float) == "number"

    def test_bool(self):
        assert _tipo_a_json(bool) == "boolean"

    def test_list(self):
        assert _tipo_a_json(list) == "array"

    def test_dict(self):
        assert _tipo_a_json(dict) == "object"

    def test_tipo_desconocido_devuelve_string(self):
        class Raro:
            pass
        assert _tipo_a_json(Raro) == "string"


# ─── Pluma.crear ─────────────────────────────────────────────────────────────


class TestPlumaCrear:
    def test_creacion_basica(self):
        p = Pluma.crear(nombre="sumar", descripcion="Suma dos números", funcion=sumar)
        assert p.nombre == "sumar"
        assert p.descripcion == "Suma dos números"
        assert p.es_async is False
        assert p._funcion is sumar

    def test_creacion_async(self):
        p = Pluma.crear(
            nombre="buscar",
            descripcion="Busca en internet",
            funcion=buscar_async,
        )
        assert p.es_async is True

    def test_representacion_str(self):
        p = Pluma.crear(nombre="saludar", descripcion="Saluda al usuario", funcion=saludar)
        assert "saludar" in str(p)
        assert "Saluda al usuario" in str(p)

    def test_representacion_repr(self):
        p = Pluma.crear(nombre="sumar", descripcion="Suma", funcion=sumar)
        r = repr(p)
        assert "sumar" in r
        assert "a" in r  # parámetro inferido
        assert "b" in r


# ─── Pluma.desde_funcion ─────────────────────────────────────────────────────


class TestPlumaDesFuncion:
    def test_nombre_desde_funcion(self):
        p = Pluma.desde_funcion(saludar)
        assert p.nombre == "saludar"

    def test_descripcion_desde_docstring(self):
        p = Pluma.desde_funcion(buscar_async)
        assert "internet" in p.descripcion

    def test_funcion_sin_docstring(self):
        def sin_doc(x: int) -> int:
            return x * 2

        p = Pluma.desde_funcion(sin_doc)
        assert p.nombre == "sin_doc"
        assert "sin_doc" in p.descripcion


# ─── Inferencia de parámetros ─────────────────────────────────────────────────


class TestInferirParametros:
    def test_tipos_basicos(self):
        p = Pluma.crear(nombre="sumar", descripcion="", funcion=sumar)
        assert p.parametros["a"]["tipo"] == "integer"
        assert p.parametros["b"]["tipo"] == "integer"

    def test_parametro_requerido(self):
        p = Pluma.crear(nombre="saludar", descripcion="", funcion=saludar)
        assert p.parametros["nombre"]["requerido"] is True

    def test_parametro_opcional(self):
        p = Pluma.crear(nombre="saludar", descripcion="", funcion=saludar)
        assert p.parametros["formal"]["requerido"] is False
        assert p.parametros["formal"]["default"] is False

    def test_funcion_sin_tipos_asume_string(self):
        p = Pluma.crear(nombre="sin_tipos", descripcion="", funcion=sin_tipos)
        assert p.parametros["x"]["tipo"] == "string"
        assert p.parametros["y"]["tipo"] == "string"

    def test_excluye_self_cls(self):
        class MiClase:
            def metodo(self, valor: str) -> str:
                return valor

        obj = MiClase()
        p = Pluma.crear(nombre="metodo", descripcion="", funcion=obj.metodo)
        assert "self" not in p.parametros

    def test_descripcion_desde_docstring_google(self):
        p = Pluma.crear(nombre="buscar", descripcion="", funcion=buscar_async)
        assert "búsqueda" in p.parametros["query"]["descripcion"].lower() or \
               "query" in p.parametros["query"]["descripcion"].lower()


# ─── a_esquema_llm ───────────────────────────────────────────────────────────


class TestAEsquemaLlm:
    def setup_method(self):
        self.pluma = Pluma.crear(nombre="sumar", descripcion="Suma enteros", funcion=sumar)

    def test_estructura_raiz(self):
        schema = self.pluma.a_esquema_llm()
        assert schema["name"] == "sumar"
        assert schema["description"] == "Suma enteros"
        assert "parameters" in schema

    def test_propiedades(self):
        schema = self.pluma.a_esquema_llm()
        props = schema["parameters"]["properties"]
        assert "a" in props
        assert "b" in props
        assert props["a"]["type"] == "integer"

    def test_requeridos(self):
        schema = self.pluma.a_esquema_llm()
        reqs = schema["parameters"]["required"]
        assert "a" in reqs
        assert "b" in reqs

    def test_opcional_no_en_requeridos(self):
        p = Pluma.crear(nombre="saludar", descripcion="", funcion=saludar)
        schema = p.a_esquema_llm()
        assert "formal" not in schema["parameters"]["required"]
        assert "nombre" in schema["parameters"]["required"]

    def test_parametros_explícitos(self):
        schema_manual = {
            "query": {"tipo": "string", "requerido": True, "descripcion": "Búsqueda"}
        }
        p = Pluma.crear(
            nombre="buscar",
            descripcion="Busca",
            funcion=lambda query: query,
            parametros=schema_manual,
        )
        schema = p.a_esquema_llm()
        assert schema["parameters"]["properties"]["query"]["type"] == "string"


# ─── a_esquema_anthropic ─────────────────────────────────────────────────────


class TestAEsquemaAnthropic:
    def test_usa_input_schema(self):
        p = Pluma.crear(nombre="sumar", descripcion="Suma", funcion=sumar)
        schema = p.a_esquema_anthropic()
        assert "input_schema" in schema
        assert "parameters" not in schema
        assert schema["name"] == "sumar"


# ─── Ejecución síncrona ──────────────────────────────────────────────────────


class TestEjecucionSincrona:
    def test_ejecutar_basico(self):
        p = Pluma.crear(nombre="sumar", descripcion="", funcion=sumar)
        assert p.ejecutar(a=3, b=4) == 7

    def test_call_directo(self):
        p = Pluma.crear(nombre="sumar", descripcion="", funcion=sumar)
        assert p(a=10, b=20) == 30

    def test_trazar_alias(self):
        p = Pluma.crear(nombre="sumar", descripcion="", funcion=sumar)
        assert p.trazar(a=1, b=1) == 2

    def test_con_parametro_opcional(self):
        p = Pluma.crear(nombre="saludar", descripcion="", funcion=saludar)
        assert p(nombre="Rodrigo") == "¡Hola, Rodrigo!"
        assert p(nombre="Rodrigo", formal=True) == "Buenos días, Rodrigo."

    def test_sin_funcion_lanza_error(self):
        p = Pluma(nombre="vacia", descripcion="Sin función")
        with pytest.raises(RuntimeError, match="no tiene función"):
            p.ejecutar()


# ─── Ejecución asíncrona ─────────────────────────────────────────────────────


class TestEjecucionAsincrona:
    @pytest.mark.asyncio
    async def test_ejecutar_async_funcion_async(self):
        p = Pluma.crear(nombre="buscar", descripcion="", funcion=buscar_async)
        resultado = await p.ejecutar_async(query="Python")
        assert "Python" in resultado

    @pytest.mark.asyncio
    async def test_ejecutar_async_funcion_sincrona(self):
        p = Pluma.crear(nombre="sumar", descripcion="", funcion=sumar)
        resultado = await p.ejecutar_async(a=5, b=5)
        assert resultado == 10

    @pytest.mark.asyncio
    async def test_trazar_async_alias(self):
        p = Pluma.crear(nombre="buscar", descripcion="", funcion=buscar_async)
        resultado = await p.trazar_async(query="gallo programador")
        assert "gallo programador" in resultado

    def test_ejecutar_funcion_async_desde_sincrono(self):
        """ejecutar() debe poder llamar funciones async desde contexto síncrono."""
        p = Pluma.crear(nombre="buscar", descripcion="", funcion=buscar_async)
        resultado = p.ejecutar(query="Don Pío")
        assert "Don Pío" in resultado
