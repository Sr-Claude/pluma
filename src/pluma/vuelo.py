"""
El Vuelo: motor de ejecución del ciclo ReAct.

    Razonar → Actuar → Observar → Razonar → ... → Responder

El Plumífero piensa (consulta al LLM), actúa (ejecuta una Pluma),
observa (registra el resultado), y vuelve a pensar hasta que tiene
suficiente información para responder al usuario con confianza.

    "El águila no se apresura, pero tampoco se detiene."
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from .manuscrito import Manuscrito
from .pluma import Pluma
from .proveedores.base import Proveedor, RespuestaLLM
from .tintero import Tintero
from .tipos import EstadoVuelo, LlamadaHerramienta, Paso, ResultadoVuelo, RolMensaje


class Vuelo:
    """
    Motor de ejecución ReAct: orquesta el ciclo Razonar→Actuar→Observar.

    Recibe un mensaje, lo entrega al LLM, y si el LLM quiere usar herramientas,
    las ejecuta y devuelve los resultados al LLM para que siga razonando —
    hasta que el LLM produce una respuesta final sin necesitar más herramientas.

    Uso:

        vuelo = Vuelo(
            proveedor=ProveedorOllama(),
            tintero=Tintero(),
            plumas=[pluma_buscar, pluma_calcular],
            manuscrito=MANUSCRITO_ASISTENTE,
            max_pasos=10,
        )
        resultado = await vuelo.volar("¿Cuánto es la raíz cuadrada de 144?")
        print(resultado.mensaje_final)
    """

    def __init__(
        self,
        proveedor: Proveedor,
        tintero: Tintero | None = None,
        plumas: list[Pluma] | None = None,
        manuscrito: Manuscrito | None = None,
        max_pasos: int = 10,
    ) -> None:
        self.proveedor = proveedor
        self.tintero = Tintero() if tintero is None else tintero
        self.plumas: dict[str, Pluma] = {p.nombre: p for p in (plumas or [])}
        self.manuscrito = manuscrito
        self.max_pasos = max_pasos

    # ─── API principal ────────────────────────────────────────────────────────

    async def volar(self, mensaje: str) -> ResultadoVuelo:
        """
        Ejecuta el ciclo ReAct completo para un mensaje del usuario.

        Flujo:
        1. Añade el mensaje del usuario al tintero
        2. Ciclo: pensar → actuar → observar → pensar → ...
        3. Devuelve ResultadoVuelo con todos los pasos registrados

        Args:
            mensaje: El mensaje del usuario que inicia el vuelo.

        Returns:
            ResultadoVuelo con estado, mensaje final, pasos y estadísticas.
        """
        inicio = time.monotonic()
        pasos: list[Paso] = []
        tokens_totales = 0
        numero_paso = 0
        llamadas_vistas: set[str] = set()

        # Setup inicial
        self.tintero.escribir_usuario(mensaje)
        if self.manuscrito and not self.tintero.leer_por_rol(RolMensaje.SISTEMA):
            self.tintero.escribir_sistema(self.manuscrito.a_prompt_sistema())

        herramientas_schema = [p.a_esquema_llm() for p in self.plumas.values()]

        try:
            while numero_paso < self.max_pasos:
                numero_paso += 1
                t_iteracion = time.monotonic()

                # ── PENSANDO: consultar el LLM ────────────────────────────────
                respuesta = await self._pensar(herramientas_schema)
                tokens_totales += respuesta.tokens_totales

                # ── Sin herramientas: el LLM respondió directamente ───────────
                if not respuesta.quiere_usar_herramienta:
                    mensaje_final = respuesta.contenido
                    self.tintero.escribir_plumifero(mensaje_final)
                    pasos.append(Paso(
                        numero=numero_paso,
                        estado=EstadoVuelo.FINALIZADO,
                        pensamiento=mensaje_final,
                        duracion_ms=(time.monotonic() - t_iteracion) * 1000,
                    ))
                    return ResultadoVuelo(
                        estado=EstadoVuelo.FINALIZADO,
                        mensaje_final=mensaje_final,
                        pasos=pasos,
                        tokens_usados=tokens_totales,
                        duracion_segundos=time.monotonic() - inicio,
                    )

                # ── Con herramientas: ejecutar cada llamada ───────────────────
                for idx, llamada in enumerate(respuesta.llamadas):
                    if idx > 0:
                        # Cada herramienta adicional en el mismo turno cuenta como paso propio
                        numero_paso += 1

                    t_accion = time.monotonic()

                    # Prevención de bucles infinitos
                    clave = self._clave_llamada(llamada)
                    if clave in llamadas_vistas:
                        pensamiento_final = (
                            respuesta.contenido
                            or "He llegado a un punto de repetición y no puedo avanzar más."
                        )
                        self.tintero.escribir_plumifero(pensamiento_final)
                        pasos.append(Paso(
                            numero=numero_paso,
                            estado=EstadoVuelo.FINALIZADO,
                            pensamiento=pensamiento_final,
                            accion=llamada.nombre,
                            argumentos=llamada.argumentos,
                            duracion_ms=(time.monotonic() - t_accion) * 1000,
                        ))
                        return ResultadoVuelo(
                            estado=EstadoVuelo.FINALIZADO,
                            mensaje_final=pensamiento_final,
                            pasos=pasos,
                            tokens_usados=tokens_totales,
                            duracion_segundos=time.monotonic() - inicio,
                        )
                    llamadas_vistas.add(clave)

                    # ── ESCRIBIENDO + OBSERVANDO ──────────────────────────────
                    observacion = await self._actuar(llamada)

                    pasos.append(Paso(
                        numero=numero_paso,
                        estado=EstadoVuelo.OBSERVANDO,
                        # Solo el primer paso del turno captura el pensamiento del LLM
                        pensamiento=respuesta.contenido if idx == 0 else None,
                        accion=llamada.nombre,
                        argumentos=llamada.argumentos,
                        observacion=observacion,
                        duracion_ms=(time.monotonic() - t_accion) * 1000,
                    ))

                    # Añadir resultado al tintero para la siguiente iteración
                    self.tintero.escribir_herramienta(llamada.nombre, observacion)

            # ── Max pasos alcanzado: forzar respuesta sin herramientas ────────
            t_final = time.monotonic()
            respuesta_final = await self._pensar([])
            tokens_totales += respuesta_final.tokens_totales
            mensaje_final = (
                respuesta_final.contenido
                or "He alcanzado el límite de pasos de razonamiento sin llegar a una conclusión."
            )
            self.tintero.escribir_plumifero(mensaje_final)
            pasos.append(Paso(
                numero=numero_paso + 1,
                estado=EstadoVuelo.FINALIZADO,
                pensamiento=mensaje_final,
                duracion_ms=(time.monotonic() - t_final) * 1000,
            ))
            return ResultadoVuelo(
                estado=EstadoVuelo.FINALIZADO,
                mensaje_final=mensaje_final,
                pasos=pasos,
                tokens_usados=tokens_totales,
                duracion_segundos=time.monotonic() - inicio,
            )

        except Exception as exc:
            error_msg = str(exc)
            return ResultadoVuelo(
                estado=EstadoVuelo.ERROR,
                mensaje_final=f"Error durante el vuelo: {error_msg}",
                pasos=pasos,
                tokens_usados=tokens_totales,
                duracion_segundos=time.monotonic() - inicio,
                error=error_msg,
            )

    # ─── Helpers internos ─────────────────────────────────────────────────────

    async def _pensar(self, herramientas_schema: list[dict[str, Any]]) -> RespuestaLLM:
        """Consulta el LLM con el estado actual del tintero."""
        mensajes = self.tintero.leer_todo()
        return await self.proveedor.generar(
            mensajes=mensajes,
            herramientas=herramientas_schema or None,
        )

    async def _actuar(self, llamada: LlamadaHerramienta) -> str:
        """
        Ejecuta una Pluma y devuelve el resultado como string.

        Si la herramienta no existe o falla, devuelve un mensaje de error
        descriptivo para que el LLM pueda adaptarse en la siguiente iteración.
        """
        pluma = self.plumas.get(llamada.nombre)
        if pluma is None:
            disponibles = list(self.plumas.keys())
            return (
                f"Error: herramienta '{llamada.nombre}' no encontrada. "
                f"Herramientas disponibles: {disponibles}"
            )
        try:
            resultado = await pluma.ejecutar_async(**llamada.argumentos)
            return str(resultado)
        except Exception as exc:
            return f"Error ejecutando '{llamada.nombre}': {exc}"

    @staticmethod
    def _clave_llamada(llamada: LlamadaHerramienta) -> str:
        """Genera una clave única para detectar llamadas repetidas (bucles)."""
        args_json = json.dumps(llamada.argumentos, sort_keys=True, ensure_ascii=False)
        args_hash = hashlib.md5(args_json.encode()).hexdigest()[:8]  # noqa: S324
        return f"{llamada.nombre}:{args_hash}"

    # ─── Gestión de plumas ────────────────────────────────────────────────────

    def agregar_pluma(self, pluma: Pluma) -> "Vuelo":
        """Registra una nueva Pluma. Devuelve self para encadenamiento."""
        self.plumas[pluma.nombre] = pluma
        return self

    def remover_pluma(self, nombre: str) -> "Vuelo":
        """Elimina una Pluma por nombre. Devuelve self para encadenamiento."""
        self.plumas.pop(nombre, None)
        return self

    @property
    def plumas_disponibles(self) -> list[str]:
        """Lista de nombres de Plumas actualmente registradas."""
        return list(self.plumas.keys())

    # ─── Dunder ───────────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"Vuelo("
            f"proveedor={self.proveedor.__class__.__name__}, "
            f"plumas={self.plumas_disponibles}, "
            f"max_pasos={self.max_pasos})"
        )
