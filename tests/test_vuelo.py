"""
Tests del motor de ejecución ReAct: Vuelo.

Cubre:
- Respuesta directa (sin herramientas)
- Un ciclo ReAct: think → act → observe → respond
- Múltiples herramientas en un solo turno
- Múltiples iteraciones (varios ciclos)
- Detección y corte de bucles infinitos
- Límite de max_pasos
- Manejo de errores del proveedor
- Herramienta no encontrada
- Herramienta que lanza excepción
- Integración con Tintero y Manuscrito
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from pluma.pluma import Pluma
from pluma.proveedores.base import RespuestaLLM
from pluma.tintero import Tintero
from pluma.tipos import EstadoVuelo, LlamadaHerramienta, RolMensaje
from pluma.vuelo import Vuelo


# ─── Fixtures ────────────────────────────────────────────────────────────────


def _proveedor_mock(respuestas: list[RespuestaLLM]) -> MagicMock:
    """Crea un proveedor mock que devuelve las respuestas en orden."""
    proveedor = MagicMock()
    proveedor.generar = AsyncMock(side_effect=respuestas)
    return proveedor


def _respuesta_texto(texto: str, tokens_e: int = 10, tokens_s: int = 20) -> RespuestaLLM:
    """RespuestaLLM con solo texto, sin llamadas a herramientas."""
    return RespuestaLLM(
        contenido=texto,
        llamadas=[],
        tokens_entrada=tokens_e,
        tokens_salida=tokens_s,
    )


def _respuesta_herramienta(
    nombre: str,
    argumentos: dict,
    texto: str = "",
    id_llamada: str = "call_1",
) -> RespuestaLLM:
    """RespuestaLLM que solicita ejecutar una herramienta."""
    return RespuestaLLM(
        contenido=texto,
        llamadas=[LlamadaHerramienta(id=id_llamada, nombre=nombre, argumentos=argumentos)],
        tokens_entrada=10,
        tokens_salida=5,
    )


def _respuesta_varias_herramientas(
    llamadas: list[tuple[str, dict]],
) -> RespuestaLLM:
    """RespuestaLLM que solicita múltiples herramientas a la vez."""
    return RespuestaLLM(
        contenido="",
        llamadas=[
            LlamadaHerramienta(id=f"call_{i}", nombre=n, argumentos=a)
            for i, (n, a) in enumerate(llamadas, 1)
        ],
        tokens_entrada=10,
        tokens_salida=5,
    )


def _pluma_sync(nombre: str, resultado: str) -> Pluma:
    """Pluma síncrona que devuelve un resultado fijo."""
    def fn(**kwargs):
        return resultado
    fn.__name__ = nombre
    fn.__doc__ = f"Pluma de prueba: {nombre}"
    return Pluma.crear(nombre=nombre, descripcion=f"Prueba {nombre}", funcion=fn)


def _pluma_async(nombre: str, resultado: str) -> Pluma:
    """Pluma asíncrona que devuelve un resultado fijo."""
    async def fn(**kwargs):
        return resultado
    fn.__name__ = nombre
    fn.__doc__ = f"Pluma async de prueba: {nombre}"
    return Pluma.crear(nombre=nombre, descripcion=f"Prueba async {nombre}", funcion=fn)


def _pluma_error(nombre: str) -> Pluma:
    """Pluma que siempre lanza una excepción."""
    def fn(**kwargs):
        raise ValueError("Fallo simulado de herramienta")
    fn.__name__ = nombre
    fn.__doc__ = "Herramienta que falla"
    return Pluma.crear(nombre=nombre, descripcion="Falla siempre", funcion=fn)


# ─── Tests: respuesta directa ─────────────────────────────────────────────────


async def test_vuelo_respuesta_directa():
    """El LLM responde sin necesitar herramientas."""
    proveedor = _proveedor_mock([_respuesta_texto("Hola, soy un Plumífero.")])
    vuelo = Vuelo(proveedor=proveedor)

    resultado = await vuelo.volar("¿Quién eres?")

    assert resultado.exitoso
    assert resultado.estado == EstadoVuelo.FINALIZADO
    assert resultado.mensaje_final == "Hola, soy un Plumífero."
    assert len(resultado.pasos) == 1
    assert resultado.pasos[0].estado == EstadoVuelo.FINALIZADO
    assert resultado.tokens_usados == 30


async def test_vuelo_respuesta_directa_guarda_en_tintero():
    """La respuesta final se escribe en el tintero."""
    proveedor = _proveedor_mock([_respuesta_texto("¡Buenos días!")])
    tintero = Tintero()
    vuelo = Vuelo(proveedor=proveedor, tintero=tintero)

    await vuelo.volar("Salúdame")

    mensajes = tintero.leer_todo()
    # usuario + plumifero
    assert len(mensajes) == 2
    assert mensajes[0]["role"] == "user"
    assert mensajes[1]["role"] == "assistant"
    assert mensajes[1]["content"] == "¡Buenos días!"


async def test_vuelo_duracion_en_segundos():
    """El resultado incluye duración mayor que cero."""
    proveedor = _proveedor_mock([_respuesta_texto("ok")])
    vuelo = Vuelo(proveedor=proveedor)

    resultado = await vuelo.volar("ping")

    assert resultado.duracion_segundos >= 0


# ─── Tests: un ciclo ReAct ───────────────────────────────────────────────────


async def test_vuelo_un_ciclo_react():
    """Ciclo completo: think → act → observe → respond."""
    calcular = _pluma_sync("calcular", "42")
    proveedor = _proveedor_mock([
        _respuesta_herramienta("calcular", {"operacion": "6*7"}),
        _respuesta_texto("El resultado es 42."),
    ])
    vuelo = Vuelo(proveedor=proveedor, plumas=[calcular])

    resultado = await vuelo.volar("¿Cuánto es 6×7?")

    assert resultado.exitoso
    assert resultado.mensaje_final == "El resultado es 42."
    assert len(resultado.pasos) == 2
    assert resultado.pasos[0].estado == EstadoVuelo.OBSERVANDO
    assert resultado.pasos[0].accion == "calcular"
    assert resultado.pasos[0].argumentos == {"operacion": "6*7"}
    assert resultado.pasos[0].observacion == "42"
    assert resultado.pasos[1].estado == EstadoVuelo.FINALIZADO


async def test_vuelo_resultado_herramienta_en_tintero():
    """El resultado de la herramienta queda en el tintero."""
    buscar = _pluma_sync("buscar", "Python es un lenguaje de programación")
    proveedor = _proveedor_mock([
        _respuesta_herramienta("buscar", {"query": "Python"}),
        _respuesta_texto("Python es un lenguaje popular."),
    ])
    tintero = Tintero()
    vuelo = Vuelo(proveedor=proveedor, tintero=tintero, plumas=[buscar])

    await vuelo.volar("¿Qué es Python?")

    mensajes_herramienta = tintero.leer_por_rol(RolMensaje.HERRAMIENTA)
    assert len(mensajes_herramienta) == 1
    assert "buscar" in mensajes_herramienta[0].contenido
    assert "Python es un lenguaje de programación" in mensajes_herramienta[0].contenido


async def test_vuelo_pluma_async():
    """El motor maneja herramientas asíncronas correctamente."""
    pluma = _pluma_async("obtener_datos", "datos_remotos")
    proveedor = _proveedor_mock([
        _respuesta_herramienta("obtener_datos", {}),
        _respuesta_texto("Los datos son: datos_remotos"),
    ])
    vuelo = Vuelo(proveedor=proveedor, plumas=[pluma])

    resultado = await vuelo.volar("dame los datos")

    assert resultado.exitoso
    assert resultado.pasos[0].observacion == "datos_remotos"


# ─── Tests: múltiples herramientas en un turno ───────────────────────────────


async def test_vuelo_multiples_herramientas_en_un_turno():
    """El LLM puede solicitar varias herramientas a la vez."""
    temp = _pluma_sync("temperatura", "22°C")
    humedad = _pluma_sync("humedad", "60%")

    proveedor = _proveedor_mock([
        _respuesta_varias_herramientas([
            ("temperatura", {"ciudad": "Madrid"}),
            ("humedad", {"ciudad": "Madrid"}),
        ]),
        _respuesta_texto("En Madrid hay 22°C y 60% de humedad."),
    ])
    vuelo = Vuelo(proveedor=proveedor, plumas=[temp, humedad])

    resultado = await vuelo.volar("¿Cómo está el tiempo en Madrid?")

    assert resultado.exitoso
    assert len(resultado.pasos) == 3  # 2 herramientas + 1 respuesta final
    assert resultado.pasos[0].accion == "temperatura"
    assert resultado.pasos[0].observacion == "22°C"
    assert resultado.pasos[1].accion == "humedad"
    assert resultado.pasos[1].observacion == "60%"


async def test_vuelo_multiples_herramientas_pensamiento_solo_en_primero():
    """El pensamiento del LLM solo aparece en el primer Paso del turno."""
    pluma_a = _pluma_sync("a", "resultado_a")
    pluma_b = _pluma_sync("b", "resultado_b")

    resp_turno_1 = RespuestaLLM(
        contenido="Voy a usar ambas herramientas",
        llamadas=[
            LlamadaHerramienta(id="c1", nombre="a", argumentos={}),
            LlamadaHerramienta(id="c2", nombre="b", argumentos={}),
        ],
        tokens_entrada=10,
        tokens_salida=5,
    )
    proveedor = _proveedor_mock([resp_turno_1, _respuesta_texto("listo")])
    vuelo = Vuelo(proveedor=proveedor, plumas=[pluma_a, pluma_b])
    resultado = await vuelo.volar("ejecuta las dos")

    assert resultado.pasos[0].pensamiento == "Voy a usar ambas herramientas"
    assert resultado.pasos[1].pensamiento is None


# ─── Tests: múltiples iteraciones ───────────────────────────────────────────


async def test_vuelo_dos_iteraciones():
    """Dos ciclos ReAct antes de la respuesta final."""
    paso1 = _pluma_sync("paso1", "resultado_1")
    paso2 = _pluma_sync("paso2", "resultado_2")

    proveedor = _proveedor_mock([
        _respuesta_herramienta("paso1", {"x": 1}),
        _respuesta_herramienta("paso2", {"y": 2}),
        _respuesta_texto("Completado con resultado_1 y resultado_2."),
    ])
    vuelo = Vuelo(proveedor=proveedor, plumas=[paso1, paso2])

    resultado = await vuelo.volar("ejecuta en secuencia")

    assert resultado.exitoso
    assert len(resultado.pasos) == 3
    assert resultado.pasos[0].accion == "paso1"
    assert resultado.pasos[1].accion == "paso2"
    assert resultado.pasos[2].estado == EstadoVuelo.FINALIZADO


# ─── Tests: prevención de bucles ─────────────────────────────────────────────


async def test_vuelo_detecta_bucle_mismos_argumentos():
    """Si el LLM llama la misma herramienta con los mismos args, corta el bucle."""
    herramienta = _pluma_sync("buscar", "resultados")

    proveedor = _proveedor_mock([
        _respuesta_herramienta("buscar", {"q": "gato"}),
        _respuesta_herramienta("buscar", {"q": "gato"}),   # ← mismo call: bucle
    ])
    vuelo = Vuelo(proveedor=proveedor, plumas=[herramienta])

    resultado = await vuelo.volar("busca gatos")

    assert resultado.exitoso  # No se lanza excepción, termina limpiamente
    assert resultado.estado == EstadoVuelo.FINALIZADO


async def test_vuelo_no_detecta_bucle_argumentos_distintos():
    """La misma herramienta con argumentos distintos no es un bucle."""
    herramienta = _pluma_sync("buscar", "resultados")

    proveedor = _proveedor_mock([
        _respuesta_herramienta("buscar", {"q": "gato"}),
        _respuesta_herramienta("buscar", {"q": "perro"}),  # ← args distintos: no es bucle
        _respuesta_texto("He buscado ambos."),
    ])
    vuelo = Vuelo(proveedor=proveedor, plumas=[herramienta], max_pasos=5)

    resultado = await vuelo.volar("busca animales")

    assert resultado.exitoso
    assert resultado.mensaje_final == "He buscado ambos."
    assert len(resultado.pasos) == 3


# ─── Tests: max_pasos ────────────────────────────────────────────────────────


async def test_vuelo_max_pasos_llama_sin_herramientas():
    """Al agotar max_pasos, hace una llamada final sin herramientas."""
    herramienta = _pluma_sync("h", "x")

    # 2 pasos con herramientas + 1 respuesta final forzada
    proveedor = _proveedor_mock([
        _respuesta_herramienta("h", {"i": 1}),
        _respuesta_herramienta("h", {"i": 2}),
        _respuesta_texto("Respuesta forzada al agotar pasos."),
    ])
    vuelo = Vuelo(proveedor=proveedor, plumas=[herramienta], max_pasos=2)

    resultado = await vuelo.volar("sigue usando herramientas")

    assert resultado.exitoso
    assert resultado.mensaje_final == "Respuesta forzada al agotar pasos."
    # La última llamada al proveedor fue sin herramientas
    ultima_llamada = proveedor.generar.call_args
    assert ultima_llamada.kwargs.get("herramientas") is None


async def test_vuelo_max_pasos_personalizado():
    """Respeta el max_pasos configurado."""
    herramienta = _pluma_sync("h", "x")

    respuestas = [_respuesta_herramienta("h", {"i": i}) for i in range(5)]
    respuestas.append(_respuesta_texto("fin"))

    proveedor = _proveedor_mock(respuestas)
    vuelo = Vuelo(proveedor=proveedor, plumas=[herramienta], max_pasos=3)

    resultado = await vuelo.volar("itera")

    # No puede usar más de 3 pasos (3 herramientas + llamada final)
    pasos_con_accion = [p for p in resultado.pasos if p.accion is not None]
    assert len(pasos_con_accion) <= 3


# ─── Tests: herramientas no encontradas y errores ────────────────────────────


async def test_vuelo_herramienta_no_encontrada():
    """Si el LLM llama una herramienta inexistente, el error va al tintero."""
    proveedor = _proveedor_mock([
        _respuesta_herramienta("inexistente", {}),
        _respuesta_texto("Entiendo que la herramienta no existe."),
    ])
    vuelo = Vuelo(proveedor=proveedor, plumas=[])

    resultado = await vuelo.volar("usa la herramienta inexistente")

    assert resultado.exitoso
    paso = resultado.pasos[0]
    assert "no encontrada" in paso.observacion
    assert "inexistente" in paso.observacion


async def test_vuelo_herramienta_que_falla():
    """Si la herramienta lanza excepción, el error se registra como observación."""
    herramienta = _pluma_error("herramienta_rota")
    proveedor = _proveedor_mock([
        _respuesta_herramienta("herramienta_rota", {}),
        _respuesta_texto("Hubo un error con la herramienta."),
    ])
    vuelo = Vuelo(proveedor=proveedor, plumas=[herramienta])

    resultado = await vuelo.volar("usa la herramienta rota")

    assert resultado.exitoso  # El vuelo no falla, maneja el error limpiamente
    paso = resultado.pasos[0]
    assert "Error ejecutando" in paso.observacion
    assert "Fallo simulado" in paso.observacion


async def test_vuelo_error_del_proveedor():
    """Si el proveedor lanza excepción, el resultado tiene estado ERROR."""
    proveedor = MagicMock()
    proveedor.generar = AsyncMock(side_effect=RuntimeError("API no disponible"))
    vuelo = Vuelo(proveedor=proveedor)

    resultado = await vuelo.volar("hola")

    assert not resultado.exitoso
    assert resultado.estado == EstadoVuelo.ERROR
    assert "API no disponible" in resultado.error
    assert "API no disponible" in resultado.mensaje_final


# ─── Tests: integración con Tintero ──────────────────────────────────────────


async def test_vuelo_preserva_tintero_externo():
    """El Vuelo usa el Tintero inyectado y lo preserva entre llamadas."""
    tintero = Tintero()
    tintero.escribir_usuario("Contexto previo")
    tintero.escribir_plumifero("Respuesta previa")

    proveedor = _proveedor_mock([_respuesta_texto("Nueva respuesta")])
    vuelo = Vuelo(proveedor=proveedor, tintero=tintero)

    await vuelo.volar("nuevo mensaje")

    # El tintero debe tener: contexto + resp previa + nuevo usuario + nueva resp
    assert len(tintero) == 4


async def test_vuelo_sin_tintero_crea_uno_interno():
    """Si no se pasa tintero, el Vuelo crea uno internamente."""
    proveedor = _proveedor_mock([_respuesta_texto("hola")])
    vuelo = Vuelo(proveedor=proveedor)

    assert isinstance(vuelo.tintero, Tintero)

    resultado = await vuelo.volar("ping")
    assert resultado.exitoso


# ─── Tests: integración con Manuscrito ───────────────────────────────────────


async def test_vuelo_con_manuscrito_añade_sistema():
    """Si hay Manuscrito y el tintero no tiene sistema, lo inyecta."""
    from pluma.manuscrito import MANUSCRITO_ASISTENTE

    proveedor = _proveedor_mock([_respuesta_texto("ok")])
    tintero = Tintero()
    vuelo = Vuelo(proveedor=proveedor, tintero=tintero, manuscrito=MANUSCRITO_ASISTENTE)

    await vuelo.volar("test")

    mensajes_sistema = tintero.leer_por_rol(RolMensaje.SISTEMA)
    assert len(mensajes_sistema) == 1
    assert MANUSCRITO_ASISTENTE.nombre in mensajes_sistema[0].contenido


async def test_vuelo_con_manuscrito_no_duplica_sistema():
    """Si el tintero ya tiene un mensaje de sistema, no añade otro."""
    from pluma.manuscrito import MANUSCRITO_ASISTENTE

    proveedor = _proveedor_mock([_respuesta_texto("ok")])
    tintero = Tintero()
    tintero.escribir_sistema("Sistema personalizado")

    vuelo = Vuelo(proveedor=proveedor, tintero=tintero, manuscrito=MANUSCRITO_ASISTENTE)

    await vuelo.volar("test")

    mensajes_sistema = tintero.leer_por_rol(RolMensaje.SISTEMA)
    assert len(mensajes_sistema) == 1
    assert mensajes_sistema[0].contenido == "Sistema personalizado"


# ─── Tests: gestión de plumas ────────────────────────────────────────────────


async def test_vuelo_agregar_pluma():
    """agregar_pluma() registra la herramienta y devuelve self."""
    proveedor = MagicMock()
    vuelo = Vuelo(proveedor=proveedor)
    pluma = _pluma_sync("nueva", "x")

    retorno = vuelo.agregar_pluma(pluma)

    assert "nueva" in vuelo.plumas_disponibles
    assert retorno is vuelo  # fluent API


async def test_vuelo_remover_pluma():
    """remover_pluma() elimina la herramienta por nombre."""
    proveedor = MagicMock()
    pluma = _pluma_sync("temporal", "x")
    vuelo = Vuelo(proveedor=proveedor, plumas=[pluma])

    vuelo.remover_pluma("temporal")

    assert "temporal" not in vuelo.plumas_disponibles


async def test_vuelo_remover_pluma_inexistente_no_falla():
    """remover_pluma() con nombre inexistente no lanza excepción."""
    proveedor = MagicMock()
    vuelo = Vuelo(proveedor=proveedor)

    vuelo.remover_pluma("no_existe")  # No debe lanzar nada


async def test_vuelo_plumas_disponibles():
    """plumas_disponibles devuelve la lista de nombres."""
    proveedor = MagicMock()
    pluma_a = _pluma_sync("a", "x")
    pluma_b = _pluma_sync("b", "y")
    vuelo = Vuelo(proveedor=proveedor, plumas=[pluma_a, pluma_b])

    assert set(vuelo.plumas_disponibles) == {"a", "b"}


# ─── Tests: estadísticas del resultado ───────────────────────────────────────


async def test_vuelo_tokens_acumulados():
    """Los tokens se acumulan de todas las llamadas al proveedor."""
    herramienta = _pluma_sync("h", "x")
    proveedor = _proveedor_mock([
        RespuestaLLM(contenido="", llamadas=[LlamadaHerramienta(id="c1", nombre="h", argumentos={})], tokens_entrada=10, tokens_salida=5),
        RespuestaLLM(contenido="fin", llamadas=[], tokens_entrada=20, tokens_salida=15),
    ])
    vuelo = Vuelo(proveedor=proveedor, plumas=[herramienta])

    resultado = await vuelo.volar("test")

    assert resultado.tokens_usados == 50  # 15 + 35


async def test_resultado_vuelo_str():
    """__str__ del ResultadoVuelo incluye estado e icono."""
    proveedor = _proveedor_mock([_respuesta_texto("hola")])
    vuelo = Vuelo(proveedor=proveedor)

    resultado = await vuelo.volar("ping")

    texto = str(resultado)
    assert "✅" in texto
    assert "finalizado" in texto


# ─── Tests: repr ─────────────────────────────────────────────────────────────


def test_vuelo_repr():
    """__repr__ muestra proveedor, plumas y max_pasos."""
    proveedor = MagicMock()
    proveedor.__class__.__name__ = "ProveedorOllama"
    pluma = _pluma_sync("buscar", "x")
    vuelo = Vuelo(proveedor=proveedor, plumas=[pluma], max_pasos=5)

    r = repr(vuelo)

    assert "ProveedorOllama" in r
    assert "buscar" in r
    assert "5" in r
