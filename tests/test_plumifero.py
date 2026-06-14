"""
Tests del Plumífero: la clase principal del framework.

Cubre:
- Instanciación básica y propiedades
- dialogar(): chat simple sin herramientas
- volar(): ciclo ReAct con herramientas
- dictar(): streaming chunk a chunk
- emplumar() / desplumar(): gestión de herramientas
- historia() / reiniciar(): gestión de memoria
- Aliases poéticos: pensar(), recordar(), emprender_el_vuelo()
- _asegurar_sistema(): inyección de prompt de sistema
- Multi-turno: conversación continua
- Integración entre dialogar() y volar() compartiendo tintero
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from pluma.manuscrito import MANUSCRITO_ASISTENTE, Manuscrito
from pluma.pluma import Pluma
from pluma.plumifero import Plumifero
from pluma.proveedores.base import RespuestaLLM
from pluma.tintero import Tintero
from pluma.tipos import EstadoVuelo, LlamadaHerramienta, RolMensaje


# ─── Fixtures ────────────────────────────────────────────────────────────────


def _proveedor_mock(*respuestas: RespuestaLLM) -> MagicMock:
    proveedor = MagicMock()
    proveedor.generar = AsyncMock(side_effect=list(respuestas))
    proveedor.__class__.__name__ = "ProveedorMock"
    return proveedor


def _resp(texto: str = "ok", tokens_e: int = 10, tokens_s: int = 20) -> RespuestaLLM:
    return RespuestaLLM(contenido=texto, llamadas=[], tokens_entrada=tokens_e, tokens_salida=tokens_s)


def _resp_herramienta(nombre: str, args: dict, id: str = "c1") -> RespuestaLLM:
    return RespuestaLLM(
        contenido="",
        llamadas=[LlamadaHerramienta(id=id, nombre=nombre, argumentos=args)],
        tokens_entrada=10,
        tokens_salida=5,
    )


def _pluma(nombre: str, resultado: str = "resultado") -> Pluma:
    def fn(**kwargs): return resultado
    fn.__name__ = nombre
    fn.__doc__ = f"Pluma {nombre}"
    return Pluma.crear(nombre=nombre, descripcion=f"Pluma {nombre}", funcion=fn)


# ─── Tests: instanciación ────────────────────────────────────────────────────


def test_plumifero_instancia_minima():
    """Se puede crear con solo un proveedor."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor)

    assert p.proveedor is proveedor
    assert p.manuscrito is None
    assert p.plumas == []
    assert isinstance(p.tintero, Tintero)
    assert p.max_pasos == 10


def test_plumifero_nombre_explicito():
    """El nombre explícito tiene prioridad sobre el manuscrito."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor, manuscrito=MANUSCRITO_ASISTENTE, nombre="Cacatúa")

    assert p.nombre == "Cacatúa"


def test_plumifero_nombre_desde_manuscrito():
    """Si no hay nombre explícito, lo toma del manuscrito."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor, manuscrito=MANUSCRITO_ASISTENTE)

    assert p.nombre == MANUSCRITO_ASISTENTE.nombre


def test_plumifero_nombre_generico():
    """Sin nombre ni manuscrito, el nombre es 'Plumífero'."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor)

    assert p.nombre == "Plumífero"


def test_plumifero_con_tintero_externo():
    """Acepta un Tintero externo y lo usa."""
    tintero = Tintero()
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor, tintero=tintero)

    assert p.tintero is tintero


def test_plumifero_sin_tintero_crea_interno():
    """Si no se pasa tintero, crea uno vacío internamente."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor)

    assert isinstance(p.tintero, Tintero)
    assert len(p.tintero) == 0


def test_plumifero_con_plumas_iniciales():
    """Acepta plumas en el constructor."""
    proveedor = _proveedor_mock()
    pluma = _pluma("buscar")
    p = Plumifero(proveedor=proveedor, plumas=[pluma])

    assert "buscar" in p.plumas_disponibles


# ─── Tests: dialogar ─────────────────────────────────────────────────────────


async def test_dialogar_basico():
    """dialogar() devuelve el texto de la respuesta del LLM."""
    proveedor = _proveedor_mock(_resp("Hola, soy Plumita."))
    p = Plumifero(proveedor=proveedor)

    respuesta = await p.dialogar("¿Quién eres?")

    assert respuesta == "Hola, soy Plumita."


async def test_dialogar_guarda_en_tintero():
    """dialogar() escribe tanto el mensaje del usuario como la respuesta."""
    proveedor = _proveedor_mock(_resp("Bien, gracias."))
    p = Plumifero(proveedor=proveedor)

    await p.dialogar("¿Cómo estás?")

    historia = p.historia()
    assert any(m["role"] == "user" and "¿Cómo estás?" in m["content"] for m in historia)
    assert any(m["role"] == "assistant" and "Bien, gracias." in m["content"] for m in historia)


async def test_dialogar_multiturn():
    """Cada llamada a dialogar() acumula el contexto en el tintero."""
    proveedor = _proveedor_mock(_resp("Me llamo Plumita."), _resp("Tengo 2 años."))
    p = Plumifero(proveedor=proveedor)

    await p.dialogar("¿Cómo te llamas?")
    await p.dialogar("¿Cuántos años tienes?")

    historia = p.historia()
    roles = [m["role"] for m in historia]
    # usuario, asistente, usuario, asistente
    assert roles.count("user") == 2
    assert roles.count("assistant") == 2


async def test_dialogar_con_manuscrito_añade_sistema_una_vez():
    """Con manuscrito, el sistema se inyecta solo en el primer dialogar()."""
    proveedor = _proveedor_mock(_resp("1"), _resp("2"))
    p = Plumifero(proveedor=proveedor, manuscrito=MANUSCRITO_ASISTENTE)

    await p.dialogar("primera")
    await p.dialogar("segunda")

    sistemas = p.tintero.leer_por_rol(RolMensaje.SISTEMA)
    assert len(sistemas) == 1


async def test_dialogar_sin_manuscrito_no_añade_sistema():
    """Sin manuscrito no se escribe ningún mensaje de sistema."""
    proveedor = _proveedor_mock(_resp("ok"))
    p = Plumifero(proveedor=proveedor)

    await p.dialogar("hola")

    sistemas = p.tintero.leer_por_rol(RolMensaje.SISTEMA)
    assert len(sistemas) == 0


# ─── Tests: volar ────────────────────────────────────────────────────────────


async def test_volar_sin_herramientas():
    """volar() funciona incluso sin herramientas registradas."""
    proveedor = _proveedor_mock(_resp("Respuesta directa."))
    p = Plumifero(proveedor=proveedor)

    resultado = await p.volar("test")

    assert resultado.exitoso
    assert resultado.mensaje_final == "Respuesta directa."


async def test_volar_con_herramienta():
    """volar() ejecuta el ciclo ReAct cuando el LLM llama una herramienta."""
    calcular = _pluma("calcular", "42")
    proveedor = _proveedor_mock(
        _resp_herramienta("calcular", {"op": "6*7"}),
        _resp("El resultado es 42."),
    )
    p = Plumifero(proveedor=proveedor, plumas=[calcular])

    resultado = await p.volar("¿Cuánto es 6×7?")

    assert resultado.exitoso
    assert resultado.mensaje_final == "El resultado es 42."
    assert resultado.pasos[0].accion == "calcular"


async def test_volar_guarda_en_tintero_compartido():
    """volar() y dialogar() comparten el mismo tintero."""
    proveedor = _proveedor_mock(
        _resp("Hola!"),
        _resp("Adiós!"),
    )
    p = Plumifero(proveedor=proveedor)

    await p.dialogar("inicio")
    await p.volar("fin")

    historia = p.historia()
    assert len([m for m in historia if m["role"] == "user"]) == 2


async def test_volar_no_duplica_sistema():
    """Si dialogar() ya inyectó el sistema, volar() no lo duplica."""
    proveedor = _proveedor_mock(_resp("ok"), _resp("ok2"))
    p = Plumifero(proveedor=proveedor, manuscrito=MANUSCRITO_ASISTENTE)

    await p.dialogar("primera")
    await p.volar("segunda")

    sistemas = p.tintero.leer_por_rol(RolMensaje.SISTEMA)
    assert len(sistemas) == 1


async def test_volar_estado_error_en_fallo():
    """volar() devuelve estado ERROR cuando el proveedor falla."""
    proveedor = MagicMock()
    proveedor.generar = AsyncMock(side_effect=RuntimeError("caída"))
    p = Plumifero(proveedor=proveedor)

    resultado = await p.volar("test")

    assert resultado.estado == EstadoVuelo.ERROR
    assert "caída" in resultado.error


# ─── Tests: dictar (streaming) ───────────────────────────────────────────────


async def test_dictar_emite_chunks():
    """dictar() emite los chunks del streaming."""
    chunks = ["Hola", ", soy", " Plumita."]

    async def _stream(*args, **kwargs):
        for c in chunks:
            yield c

    proveedor = MagicMock()
    proveedor.generar_stream = _stream
    p = Plumifero(proveedor=proveedor)

    recibidos = []
    async for chunk in p.dictar("salúdame"):
        recibidos.append(chunk)

    assert recibidos == chunks


async def test_dictar_guarda_respuesta_completa():
    """dictar() ensambla los chunks y los guarda en el tintero."""
    chunks = ["Pla", "tano"]

    async def _stream(*args, **kwargs):
        for c in chunks:
            yield c

    proveedor = MagicMock()
    proveedor.generar_stream = _stream
    p = Plumifero(proveedor=proveedor)

    async for _ in p.dictar("test"):
        pass

    mensajes_plumifero = p.tintero.leer_por_rol(RolMensaje.PLUMIFERO)
    assert len(mensajes_plumifero) == 1
    assert mensajes_plumifero[0].contenido == "Platano"


# ─── Tests: emplumar / desplumar ─────────────────────────────────────────────


def test_emplumar_añade_pluma():
    """emplumar() registra la herramienta."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor)
    pluma = _pluma("nueva")

    p.emplumar(pluma)

    assert "nueva" in p.plumas_disponibles


def test_emplumar_devuelve_self():
    """emplumar() devuelve self para encadenamiento."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor)

    retorno = p.emplumar(_pluma("a")).emplumar(_pluma("b"))

    assert retorno is p
    assert set(p.plumas_disponibles) == {"a", "b"}


def test_desplumar_elimina_pluma():
    """desplumar() elimina la herramienta."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor, plumas=[_pluma("quitar")])

    p.desplumar("quitar")

    assert "quitar" not in p.plumas_disponibles


def test_desplumar_inexistente_no_falla():
    """desplumar() con nombre que no existe es silencioso."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor)

    p.desplumar("fantasma")  # No debe lanzar nada


def test_desplumar_devuelve_self():
    """desplumar() devuelve self."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor, plumas=[_pluma("x")])

    retorno = p.desplumar("x")

    assert retorno is p


# ─── Tests: historia / reiniciar ─────────────────────────────────────────────


async def test_historia_devuelve_mensajes():
    """historia() devuelve los mensajes en formato LLM."""
    proveedor = _proveedor_mock(_resp("resp"))
    p = Plumifero(proveedor=proveedor)

    await p.dialogar("hola")

    historia = p.historia()
    assert isinstance(historia, list)
    assert all("role" in m and "content" in m for m in historia)


async def test_reiniciar_borra_tintero():
    """reiniciar() vacía el tintero."""
    proveedor = _proveedor_mock(_resp("ok"))
    p = Plumifero(proveedor=proveedor)

    await p.dialogar("algo")
    assert len(p.tintero) > 0

    p.reiniciar()

    assert len(p.tintero) == 0


async def test_reiniciar_devuelve_self():
    """reiniciar() devuelve self para encadenamiento."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor)

    retorno = p.reiniciar()

    assert retorno is p


async def test_reiniciar_permite_nuevo_sistema():
    """Tras reiniciar(), el sistema se puede inyectar de nuevo."""
    proveedor = _proveedor_mock(_resp("1"), _resp("2"))
    p = Plumifero(proveedor=proveedor, manuscrito=MANUSCRITO_ASISTENTE)

    await p.dialogar("turno 1")
    p.reiniciar()
    await p.dialogar("turno 2")

    sistemas = p.tintero.leer_por_rol(RolMensaje.SISTEMA)
    assert len(sistemas) == 1


# ─── Tests: aliases poéticos ─────────────────────────────────────────────────


async def test_pensar_es_alias_de_dialogar():
    """pensar() devuelve lo mismo que dialogar()."""
    proveedor = _proveedor_mock(_resp("reflexión"))
    p = Plumifero(proveedor=proveedor)

    respuesta = await p.pensar("¿cuál es el sentido de la vida?")

    assert respuesta == "reflexión"


def test_recordar_es_alias_de_historia():
    """recordar() devuelve lo mismo que historia()."""
    proveedor = _proveedor_mock()
    tintero = Tintero()
    tintero.escribir_usuario("test")
    p = Plumifero(proveedor=proveedor, tintero=tintero)

    assert p.recordar() == p.historia()


async def test_emprender_el_vuelo_es_alias_de_volar():
    """emprender_el_vuelo() devuelve ResultadoVuelo como volar()."""
    proveedor = _proveedor_mock(_resp("listo"))
    p = Plumifero(proveedor=proveedor)

    resultado = await p.emprender_el_vuelo("despega")

    assert resultado.exitoso


# ─── Tests: repr y str ───────────────────────────────────────────────────────


def test_plumifero_repr():
    """__repr__ incluye nombre, proveedor y plumas."""
    proveedor = _proveedor_mock()
    pluma = _pluma("buscar")
    p = Plumifero(proveedor=proveedor, nombre="Tucán", plumas=[pluma])

    r = repr(p)

    assert "Tucán" in r
    assert "ProveedorMock" in r
    assert "buscar" in r


def test_plumifero_str_con_plumas():
    """__str__ incluye nombre, número de plumas y proveedor."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor, nombre="Garza", plumas=[_pluma("a"), _pluma("b")])

    s = str(p)

    assert "Garza" in s
    assert "2" in s
    assert "ProveedorMock" in s


def test_plumifero_str_sin_plumas():
    """__str__ sin plumas omite la mención de plumas."""
    proveedor = _proveedor_mock()
    p = Plumifero(proveedor=proveedor, nombre="Gorrión")

    s = str(p)

    assert "Gorrión" in s
    assert "ProveedorMock" in s
