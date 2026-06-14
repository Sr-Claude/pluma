"""Tests del Sprint 3: el Manuscrito (personalidad y sistema de prompts)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from pluma.manuscrito import (
    MANUSCRITO_ASISTENTE,
    MANUSCRITO_POETA,
    MANUSCRITO_REVISOR,
    Manuscrito,
)


# ─── Construcción ────────────────────────────────────────────────────────────


class TestManuscritoCreacion:
    def test_campos_minimos(self):
        m = Manuscrito(
            nombre="Coco",
            proposito="Ayudar con recetas de cocina.",
            personalidad="Amigable y apasionado por la gastronomía.",
        )
        assert m.nombre == "Coco"
        assert m.tono == "profesional pero cálido, como un colega con una taza de café"
        assert m.idioma == "español"
        assert m.conocimiento_base == []
        assert m.restricciones == []
        assert m.ejemplos == []

    def test_campos_completos(self):
        m = Manuscrito(
            nombre="Tester",
            proposito="Probar todo.",
            personalidad="Minucioso.",
            tono="técnico",
            idioma="inglés",
            conocimiento_base=["pytest", "unittest"],
            restricciones=["No saltarse tests"],
            directrices_extra=["Siempre cubre edge cases."],
            saludo="Hola, vamos a testear.",
            despedida="Tests pasados. Bien.",
            ejemplos=[{"usuario": "¿Cómo mockeo?", "plumifero": "Con unittest.mock"}],
            version="2.0",
        )
        assert m.version == "2.0"
        assert len(m.conocimiento_base) == 2
        assert len(m.ejemplos) == 1

    def test_strip_whitespace(self):
        m = Manuscrito(
            nombre="  Espacios  ",
            proposito="  algo  ",
            personalidad="  carácter  ",
        )
        assert m.nombre == "Espacios"
        assert m.proposito == "algo"


# ─── a_prompt_sistema ────────────────────────────────────────────────────────


class TestAPromptSistema:
    def setup_method(self):
        self.m = Manuscrito(
            nombre="Gallo",
            proposito="Cantar al amanecer.",
            personalidad="Madrugador y enérgico.",
            conocimiento_base=["Madrugadas", "Cantos"],
            restricciones=["No cantar a medianoche"],
            directrices_extra=["Cantar fuerte."],
            ejemplos=[{"usuario": "¿A qué hora cantas?", "plumifero": "Al amanecer."}],
        )

    def test_contiene_nombre(self):
        prompt = self.m.a_prompt_sistema()
        assert "Gallo" in prompt

    def test_contiene_proposito(self):
        prompt = self.m.a_prompt_sistema()
        assert "Cantar al amanecer" in prompt

    def test_contiene_personalidad(self):
        prompt = self.m.a_prompt_sistema()
        assert "Madrugador" in prompt

    def test_contiene_tono(self):
        prompt = self.m.a_prompt_sistema()
        assert self.m.tono in prompt

    def test_contiene_idioma(self):
        prompt = self.m.a_prompt_sistema()
        assert "español" in prompt

    def test_contiene_conocimiento_base(self):
        prompt = self.m.a_prompt_sistema()
        assert "Madrugadas" in prompt
        assert "Cantos" in prompt

    def test_contiene_restricciones(self):
        prompt = self.m.a_prompt_sistema()
        assert "No cantar a medianoche" in prompt
        assert "❌" in prompt

    def test_contiene_directrices_extra(self):
        prompt = self.m.a_prompt_sistema()
        assert "Cantar fuerte" in prompt

    def test_contiene_ejemplos(self):
        prompt = self.m.a_prompt_sistema()
        assert "amanecer" in prompt.lower()

    def test_contiene_directrices_base(self):
        prompt = self.m.a_prompt_sistema()
        assert "paso a paso" in prompt

    def test_sin_conocimiento_no_hay_seccion(self):
        m = Manuscrito(nombre="Simple", proposito="Simple.", personalidad="Simple.")
        prompt = m.a_prompt_sistema()
        assert "Conocimiento Especializado" not in prompt

    def test_sin_restricciones_no_hay_seccion(self):
        m = Manuscrito(nombre="Simple", proposito="Simple.", personalidad="Simple.")
        prompt = m.a_prompt_sistema()
        assert "Restricciones" not in prompt

    def test_devuelve_string(self):
        assert isinstance(self.m.a_prompt_sistema(), str)

    def test_no_termina_con_lineas_vacias(self):
        prompt = self.m.a_prompt_sistema()
        assert not prompt.endswith("\n\n")


# ─── a_prompt_corto ──────────────────────────────────────────────────────────


class TestAPromptCorto:
    def test_contiene_nombre(self):
        m = Manuscrito(nombre="Mini", proposito="Poco.", personalidad="Breve.")
        assert "Mini" in m.a_prompt_corto()

    def test_contiene_proposito(self):
        m = Manuscrito(nombre="Mini", proposito="Hacer cosas.", personalidad="Energético.")
        assert "Hacer cosas" in m.a_prompt_corto()

    def test_mas_corto_que_sistema(self):
        m = Manuscrito(
            nombre="X",
            proposito="Y.",
            personalidad="Z.",
            conocimiento_base=["a", "b", "c"],
        )
        assert len(m.a_prompt_corto()) < len(m.a_prompt_sistema())


# ─── API fluida ───────────────────────────────────────────────────────────────


class TestAPIFluida:
    def setup_method(self):
        self.base = Manuscrito(
            nombre="Base",
            proposito="Probar API fluida.",
            personalidad="Flexible.",
        )

    def test_con_conocimiento_no_modifica_original(self):
        nuevo = self.base.con_conocimiento("Python", "Rust")
        assert len(self.base.conocimiento_base) == 0
        assert len(nuevo.conocimiento_base) == 2

    def test_con_conocimiento_acumula(self):
        m1 = self.base.con_conocimiento("Python")
        m2 = m1.con_conocimiento("Rust")
        assert "Python" in m2.conocimiento_base
        assert "Rust" in m2.conocimiento_base

    def test_con_restriccion_no_modifica_original(self):
        nuevo = self.base.con_restriccion("No mentir")
        assert len(self.base.restricciones) == 0
        assert "No mentir" in nuevo.restricciones

    def test_con_ejemplo(self):
        nuevo = self.base.con_ejemplo("Pregunta", "Respuesta")
        assert len(nuevo.ejemplos) == 1
        assert nuevo.ejemplos[0]["usuario"] == "Pregunta"
        assert nuevo.ejemplos[0]["plumifero"] == "Respuesta"

    def test_encadenamiento(self):
        resultado = (
            self.base
            .con_conocimiento("Go")
            .con_restriccion("No romper prod")
            .con_ejemplo("¿Go es bueno?", "Sí, especialmente para concurrencia.")
        )
        assert "Go" in resultado.conocimiento_base
        assert len(resultado.restricciones) == 1
        assert len(resultado.ejemplos) == 1


# ─── Serialización ────────────────────────────────────────────────────────────


class TestSerializacion:
    def setup_method(self):
        self.m = Manuscrito(
            nombre="Serial",
            proposito="Ser serializado.",
            personalidad="Persistente.",
            conocimiento_base=["JSON"],
            restricciones=["No corromperse"],
        )

    def test_a_dict(self):
        d = self.m.a_dict()
        assert isinstance(d, dict)
        assert d["nombre"] == "Serial"
        assert "creado_en" not in d  # excluido explícitamente

    def test_desde_dict(self):
        d = self.m.a_dict()
        m2 = Manuscrito.desde_dict(d)
        assert m2.nombre == self.m.nombre
        assert m2.conocimiento_base == self.m.conocimiento_base

    def test_round_trip_dict(self):
        d = self.m.a_dict()
        m2 = Manuscrito.desde_dict(d)
        assert m2.a_dict() == d

    def test_guardar_y_cargar_json(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ruta = Path(tmpdir) / "manuscrito.json"
            self.m.guardar(ruta)

            assert ruta.exists()
            contenido = json.loads(ruta.read_text(encoding="utf-8"))
            assert contenido["nombre"] == "Serial"

            m2 = Manuscrito.cargar(ruta)
            assert m2.nombre == "Serial"
            assert m2.restricciones == ["No corromperse"]

    def test_cargar_archivo_inexistente(self):
        with pytest.raises(FileNotFoundError):
            Manuscrito.cargar("/ruta/que/no/existe.json")

    def test_guardar_crea_directorios(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ruta = Path(tmpdir) / "subdir" / "otro" / "manuscrito.json"
            self.m.guardar(ruta)
            assert ruta.exists()


# ─── Manuscritos predefinidos ─────────────────────────────────────────────────


class TestManuscritosPredefinidos:
    def test_asistente_tiene_nombre(self):
        assert MANUSCRITO_ASISTENTE.nombre == "Plumita"

    def test_asistente_tiene_saludo(self):
        assert MANUSCRITO_ASISTENTE.saludo is not None
        assert len(MANUSCRITO_ASISTENTE.saludo) > 0

    def test_asistente_tiene_conocimiento(self):
        assert len(MANUSCRITO_ASISTENTE.conocimiento_base) > 0

    def test_asistente_tiene_restricciones(self):
        assert len(MANUSCRITO_ASISTENTE.restricciones) > 0

    def test_asistente_tiene_ejemplos(self):
        assert len(MANUSCRITO_ASISTENTE.ejemplos) > 0

    def test_revisor_tiene_nombre(self):
        assert MANUSCRITO_REVISOR.nombre == "Don Pío"

    def test_revisor_tiene_directrices_extra(self):
        assert any("severidad" in d.lower() or "CRÍTICO" in d
                   for d in MANUSCRITO_REVISOR.directrices_extra)

    def test_poeta_tiene_nombre(self):
        assert MANUSCRITO_POETA.nombre == "La Pluma Lírica"

    def test_todos_generan_prompt_valido(self):
        for m in [MANUSCRITO_ASISTENTE, MANUSCRITO_REVISOR, MANUSCRITO_POETA]:
            prompt = m.a_prompt_sistema()
            assert m.nombre in prompt
            assert len(prompt) > 100

    def test_todos_son_serializables(self):
        for m in [MANUSCRITO_ASISTENTE, MANUSCRITO_REVISOR, MANUSCRITO_POETA]:
            d = m.a_dict()
            m2 = Manuscrito.desde_dict(d)
            assert m2.nombre == m.nombre


# ─── __str__ y __repr__ ───────────────────────────────────────────────────────


class TestManuscritoStr:
    def test_str_contiene_nombre(self):
        m = Manuscrito(nombre="Kiko", proposito=".", personalidad=".")
        assert "Kiko" in str(m)

    def test_str_contiene_version(self):
        m = Manuscrito(nombre="Kiko", proposito=".", personalidad=".", version="3.1")
        assert "3.1" in str(m)

    def test_repr_igual_str(self):
        m = Manuscrito(nombre="Kiko", proposito=".", personalidad=".")
        assert repr(m) == str(m)
