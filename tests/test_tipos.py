"""Tests del Sprint 0: tipos fundamentales del ecosistema pluma."""

from datetime import datetime

import pytest

from pluma.tipos import (
    EstadoVuelo,
    LlamadaHerramienta,
    Mensaje,
    Paso,
    ResultadoVuelo,
    RolMensaje,
)


# ─── Mensaje ─────────────────────────────────────────────────────────────────


class TestMensaje:
    def test_creacion_basica(self):
        m = Mensaje(rol=RolMensaje.USUARIO, contenido="Hola, Plumita")
        assert m.rol == RolMensaje.USUARIO
        assert m.contenido == "Hola, Plumita"
        assert isinstance(m.timestamp, datetime)
        assert m.metadata == {}

    def test_creacion_con_metadata(self):
        m = Mensaje(rol=RolMensaje.SISTEMA, contenido="Eres un gallo", metadata={"version": 1})
        assert m.metadata["version"] == 1

    @pytest.mark.parametrize("rol,role_esperado", [
        (RolMensaje.SISTEMA, "system"),
        (RolMensaje.PLUMIFERO, "assistant"),
        (RolMensaje.USUARIO, "user"),
        (RolMensaje.HERRAMIENTA, "user"),
    ])
    def test_a_dict_mapea_roles(self, rol, role_esperado):
        m = Mensaje(rol=rol, contenido="test")
        d = m.a_dict()
        assert d["role"] == role_esperado
        assert d["content"] == "test"

    def test_a_dict_tiene_solo_role_y_content(self):
        m = Mensaje(rol=RolMensaje.USUARIO, contenido="test")
        d = m.a_dict()
        assert set(d.keys()) == {"role", "content"}


# ─── RolMensaje ──────────────────────────────────────────────────────────────


class TestRolMensaje:
    def test_valores_enum(self):
        assert RolMensaje.SISTEMA == "sistema"
        assert RolMensaje.PLUMIFERO == "plumifero"
        assert RolMensaje.USUARIO == "usuario"
        assert RolMensaje.HERRAMIENTA == "herramienta"

    def test_desde_string(self):
        assert RolMensaje("usuario") == RolMensaje.USUARIO


# ─── EstadoVuelo ─────────────────────────────────────────────────────────────


class TestEstadoVuelo:
    def test_todos_los_estados(self):
        estados = {e.value for e in EstadoVuelo}
        assert "en_reposo" in estados
        assert "pensando" in estados
        assert "escribiendo" in estados
        assert "observando" in estados
        assert "finalizado" in estados
        assert "error" in estados


# ─── Paso ────────────────────────────────────────────────────────────────────


class TestPaso:
    def test_creacion_minima(self):
        paso = Paso(numero=1, estado=EstadoVuelo.PENSANDO)
        assert paso.numero == 1
        assert paso.estado == EstadoVuelo.PENSANDO
        assert paso.pensamiento is None
        assert paso.argumentos == {}

    def test_creacion_completa(self):
        paso = Paso(
            numero=2,
            estado=EstadoVuelo.ESCRIBIENDO,
            pensamiento="Necesito buscar algo",
            accion="buscar_en_internet",
            argumentos={"query": "Python 3.12"},
            observacion="Python 3.12 fue lanzado en...",
            duracion_ms=250.5,
        )
        assert paso.accion == "buscar_en_internet"
        assert paso.argumentos["query"] == "Python 3.12"


# ─── ResultadoVuelo ──────────────────────────────────────────────────────────


class TestResultadoVuelo:
    def test_resultado_exitoso(self):
        r = ResultadoVuelo(
            estado=EstadoVuelo.FINALIZADO,
            mensaje_final="La respuesta es 42.",
            tokens_usados=120,
            duracion_segundos=1.5,
        )
        assert r.exitoso is True
        assert r.error is None
        assert r.tokens_usados == 120

    def test_resultado_con_error(self):
        r = ResultadoVuelo(
            estado=EstadoVuelo.ERROR,
            mensaje_final="",
            error="Timeout del proveedor",
        )
        assert r.exitoso is False
        assert "Timeout" in r.error

    def test_str_exitoso(self):
        r = ResultadoVuelo(
            estado=EstadoVuelo.FINALIZADO,
            mensaje_final="Hola",
            pasos=[Paso(numero=1, estado=EstadoVuelo.PENSANDO)],
        )
        s = str(r)
        assert "✅" in s
        assert "1 pasos" in s

    def test_str_error(self):
        r = ResultadoVuelo(estado=EstadoVuelo.ERROR, mensaje_final="")
        assert "❌" in str(r)


# ─── LlamadaHerramienta ──────────────────────────────────────────────────────


class TestLlamadaHerramienta:
    def test_creacion(self):
        lh = LlamadaHerramienta(
            id="call_abc123",
            nombre="buscar_en_internet",
            argumentos={"query": "gallo programador"},
        )
        assert lh.nombre == "buscar_en_internet"
        assert lh.argumentos["query"] == "gallo programador"

    def test_id_opcional(self):
        lh = LlamadaHerramienta(nombre="pluma_fecha")
        assert lh.id == ""
        assert lh.argumentos == {}
