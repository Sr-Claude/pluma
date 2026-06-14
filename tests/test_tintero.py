"""Tests del Sprint 2: el Tintero (sistema de memoria)."""

from __future__ import annotations

import pytest

from pluma.tintero import Tintero
from pluma.tipos import Mensaje, RolMensaje


# ─── Helpers ─────────────────────────────────────────────────────────────────

def llenar_tintero(tintero: Tintero, n: int) -> None:
    """Rellena el tintero con n pares usuario/plumifero."""
    for i in range(n):
        tintero.escribir_usuario(f"Mensaje usuario {i}")
        tintero.escribir_plumifero(f"Respuesta plumifero {i}")


# ─── Construcción ────────────────────────────────────────────────────────────


class TestTinteroCreacion:
    def test_creacion_vacia(self):
        t = Tintero()
        assert len(t) == 0
        assert t.resumen is None
        assert t.max_mensajes == 100

    def test_creacion_con_max(self):
        t = Tintero(max_mensajes=10)
        assert t.max_mensajes == 10

    def test_max_minimo_es_4(self):
        with pytest.raises(Exception):
            Tintero(max_mensajes=3)

    def test_bool_vacio_es_false(self):
        assert not Tintero()

    def test_bool_con_mensajes_es_true(self):
        t = Tintero()
        t.escribir_usuario("hola")
        assert t


# ─── Escritura ────────────────────────────────────────────────────────────────


class TestTinteroEscritura:
    def test_escribir_devuelve_mensaje(self):
        t = Tintero()
        m = t.escribir(RolMensaje.USUARIO, "hola")
        assert isinstance(m, Mensaje)
        assert m.contenido == "hola"

    def test_escribir_incrementa_longitud(self):
        t = Tintero()
        t.escribir_usuario("uno")
        t.escribir_plumifero("dos")
        assert len(t) == 2

    def test_escribir_sistema(self):
        t = Tintero()
        m = t.escribir_sistema("Eres un gallo")
        assert m.rol == RolMensaje.SISTEMA

    def test_escribir_usuario(self):
        t = Tintero()
        m = t.escribir_usuario("hola")
        assert m.rol == RolMensaje.USUARIO

    def test_escribir_plumifero(self):
        t = Tintero()
        m = t.escribir_plumifero("kikirikí")
        assert m.rol == RolMensaje.PLUMIFERO

    def test_escribir_herramienta(self):
        t = Tintero()
        m = t.escribir_herramienta("buscar", "Python 3.14 lanzado")
        assert m.rol == RolMensaje.HERRAMIENTA
        assert "buscar" in m.contenido
        assert "Python 3.14 lanzado" in m.contenido
        assert m.metadata["herramienta"] == "buscar"

    def test_escribir_con_metadata(self):
        t = Tintero()
        m = t.escribir(RolMensaje.USUARIO, "hola", fuente="web", version=2)
        assert m.metadata["fuente"] == "web"
        assert m.metadata["version"] == 2

    def test_orden_preservado(self):
        t = Tintero()
        t.escribir_usuario("primero")
        t.escribir_plumifero("segundo")
        t.escribir_usuario("tercero")
        assert t.mensajes[0].contenido == "primero"
        assert t.mensajes[2].contenido == "tercero"


# ─── Lectura ─────────────────────────────────────────────────────────────────


class TestTinteroLectura:
    def test_leer_ultimo_vacio(self):
        t = Tintero()
        assert t.leer_ultimo() is None

    def test_leer_ultimo(self):
        t = Tintero()
        t.escribir_usuario("primero")
        t.escribir_plumifero("segundo")
        assert t.leer_ultimo().contenido == "segundo"

    def test_leer_por_rol(self):
        t = Tintero()
        t.escribir_usuario("u1")
        t.escribir_plumifero("p1")
        t.escribir_usuario("u2")
        usuarios = t.leer_por_rol(RolMensaje.USUARIO)
        assert len(usuarios) == 2
        plumiferos = t.leer_por_rol(RolMensaje.PLUMIFERO)
        assert len(plumiferos) == 1

    def test_leer_todo_formato_llm(self):
        t = Tintero()
        t.escribir_usuario("hola")
        t.escribir_plumifero("mundo")
        contexto = t.leer_todo()
        assert len(contexto) == 2
        assert contexto[0] == {"role": "user", "content": "hola"}
        assert contexto[1] == {"role": "assistant", "content": "mundo"}

    def test_leer_todo_incluye_resumen(self):
        t = Tintero()
        t.resumen = "Conversación anterior sobre Python"
        t.escribir_usuario("nueva pregunta")
        contexto = t.leer_todo(incluir_resumen=True)
        assert contexto[0]["role"] == "system"
        assert "Python" in contexto[0]["content"]
        assert len(contexto) == 2

    def test_leer_todo_sin_resumen(self):
        t = Tintero()
        t.resumen = "algo"
        t.escribir_usuario("hola")
        contexto = t.leer_todo(incluir_resumen=False)
        assert len(contexto) == 1
        assert contexto[0]["role"] == "user"

    def test_leer_ventana(self):
        t = Tintero()
        llenar_tintero(t, 5)  # 10 mensajes
        ventana = t.leer_ventana(n=4)
        assert len(ventana) == 4

    def test_leer_ventana_incluye_resumen(self):
        t = Tintero()
        t.resumen = "Resumen previo"
        llenar_tintero(t, 3)
        ventana = t.leer_ventana(n=2, incluir_resumen=True)
        assert ventana[0]["role"] == "system"
        assert len(ventana) == 3  # 1 resumen + 2 mensajes

    def test_leer_ventana_mayor_que_mensajes(self):
        t = Tintero()
        t.escribir_usuario("solo uno")
        ventana = t.leer_ventana(n=100)
        assert len(ventana) == 1

    def test_iteracion(self):
        t = Tintero()
        t.escribir_usuario("a")
        t.escribir_plumifero("b")
        mensajes = list(t)
        assert len(mensajes) == 2
        assert all(isinstance(m, Mensaje) for m in mensajes)


# ─── Secado (compresión de memoria) ──────────────────────────────────────────


class TestTinteroSecar:
    def test_secar_vacio(self):
        t = Tintero()
        resultado = t.secar()
        assert "vacío" in resultado

    def test_secar_reduce_mensajes(self):
        t = Tintero()
        llenar_tintero(t, 4)  # 8 mensajes
        antes = len(t)
        t.secar()
        assert len(t) < antes

    def test_secar_crea_resumen(self):
        t = Tintero()
        llenar_tintero(t, 4)
        t.secar()
        assert t.resumen is not None
        assert len(t.resumen) > 0

    def test_secar_conserva_segunda_mitad(self):
        t = Tintero()
        llenar_tintero(t, 4)  # 8 mensajes: índices 0-7
        # El último mensaje antes del secado
        ultimo_antes = t.mensajes[-1].contenido
        t.secar()
        # El último mensaje debe seguir existiendo
        assert t.mensajes[-1].contenido == ultimo_antes

    def test_secar_con_funcion_personalizada(self):
        t = Tintero()
        llenar_tintero(t, 4)

        def mi_resumen(mensajes: list) -> str:
            return f"RESUMEN CUSTOM DE {len(mensajes)} MENSAJES"

        t.secar(funcion_resumen=mi_resumen)
        assert "RESUMEN CUSTOM" in t.resumen

    def test_secar_encadena_resumenes(self):
        t = Tintero()
        t.resumen = "Resumen original"
        llenar_tintero(t, 4)
        t.secar()
        assert "Resumen original" in t.resumen
        assert "Resumen adicional" in t.resumen

    def test_secar_devuelve_informe(self):
        t = Tintero()
        llenar_tintero(t, 4)
        informe = t.secar()
        assert "resumidos" in informe
        assert "conservados" in informe

    def test_recorte_automatico(self):
        """Si se supera max_mensajes, secar() se llama automáticamente."""
        t = Tintero(max_mensajes=6)
        llenar_tintero(t, 4)  # 8 mensajes → supera 6 → recorte automático
        assert len(t) <= 6
        assert t.resumen is not None


# ─── Vaciado ─────────────────────────────────────────────────────────────────


class TestTinteroVaciar:
    def test_vaciar_borra_mensajes(self):
        t = Tintero()
        llenar_tintero(t, 3)
        t.vaciar()
        assert len(t) == 0

    def test_vaciar_borra_resumen(self):
        t = Tintero()
        t.resumen = "Algo importante"
        t.vaciar()
        assert t.resumen is None

    def test_vaciar_deja_tintero_funcional(self):
        t = Tintero()
        llenar_tintero(t, 3)
        t.vaciar()
        t.escribir_usuario("empezamos de nuevo")
        assert len(t) == 1


# ─── Clonado ─────────────────────────────────────────────────────────────────


class TestTinteroClone:
    def test_clonar_es_independiente(self):
        t1 = Tintero()
        t1.escribir_usuario("original")
        t2 = t1.clonar()
        t2.escribir_usuario("solo en copia")
        assert len(t1) == 1
        assert len(t2) == 2

    def test_clonar_copia_resumen(self):
        t1 = Tintero()
        t1.resumen = "Resumen importante"
        t2 = t1.clonar()
        assert t2.resumen == "Resumen importante"


# ─── Representación ──────────────────────────────────────────────────────────


class TestTinteroStr:
    def test_str_sin_resumen(self):
        t = Tintero()
        t.escribir_usuario("hola")
        s = str(t)
        assert "1 mensajes" in s
        assert "sin resumen" in s

    def test_str_con_resumen(self):
        t = Tintero()
        t.resumen = "algo"
        s = str(t)
        assert "con resumen" in s

    def test_repr_igual_a_str(self):
        t = Tintero()
        assert repr(t) == str(t)
