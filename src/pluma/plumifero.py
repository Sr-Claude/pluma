"""
El Plumífero: el agente de IA que une todas las piezas.

    Proveedor + Manuscrito + Tintero + Plumas + Vuelo = Plumífero

Como el pájaro que lleva el nombre del framework, el Plumífero es
el ser que piensa, recuerda, usa herramientas y responde.
Es la interfaz principal que el usuario instancia y con la que habla.

    "Todo gran escritor necesita una gran pluma. El Plumífero es ambos."
"""

from __future__ import annotations

from typing import Any, AsyncIterator

from .manuscrito import Manuscrito
from .pluma import Pluma
from .proveedores.base import Proveedor, RespuestaLLM
from .tintero import Tintero
from .tipos import ResultadoVuelo, RolMensaje
from .vuelo import Vuelo


class Plumifero:
    """
    Agente de IA con personalidad, memoria y herramientas.

    Uso básico (chat simple):

        plumifero = Plumifero(
            proveedor=ProveedorOllama(),
            manuscrito=MANUSCRITO_ASISTENTE,
        )
        respuesta = await plumifero.dialogar("¿Qué es Python?")
        print(respuesta)

    Uso con herramientas (ReAct):

        plumifero = Plumifero(
            proveedor=ProveedorOpenAI(),
            plumas=[pluma_buscar, pluma_calcular],
        )
        resultado = await plumifero.volar("¿Cuánto es la raíz de 144?")
        print(resultado.mensaje_final)

    Construcción fluent:

        plumifero = (
            Plumifero(proveedor=ProveedorOllama())
            .emplumar(pluma_buscar)
            .emplumar(pluma_calcular)
        )
    """

    def __init__(
        self,
        proveedor: Proveedor,
        manuscrito: Manuscrito | None = None,
        plumas: list[Pluma] | None = None,
        tintero: Tintero | None = None,
        max_pasos: int = 10,
        nombre: str | None = None,
    ) -> None:
        self.proveedor = proveedor
        self.manuscrito = manuscrito
        self._plumas: dict[str, Pluma] = {p.nombre: p for p in (plumas or [])}
        self.tintero = Tintero() if tintero is None else tintero
        self.max_pasos = max_pasos
        self._nombre = nombre

    # ─── Propiedades ──────────────────────────────────────────────────────────

    @property
    def nombre(self) -> str:
        """Nombre del Plumífero: explícito > manuscrito > genérico."""
        if self._nombre:
            return self._nombre
        if self.manuscrito:
            return self.manuscrito.nombre
        return "Plumífero"

    @property
    def plumas(self) -> list[Pluma]:
        """Lista de Plumas actualmente registradas."""
        return list(self._plumas.values())

    @property
    def plumas_disponibles(self) -> list[str]:
        """Nombres de las Plumas actualmente registradas."""
        return list(self._plumas.keys())

    # ─── Acción principal: volar (ReAct) ─────────────────────────────────────

    async def volar(self, mensaje: str) -> ResultadoVuelo:
        """
        Ejecuta el ciclo ReAct completo para responder al mensaje.

        Razona, usa herramientas si las necesita, observa sus resultados
        y repite hasta tener una respuesta completa.

        Args:
            mensaje: El mensaje del usuario.

        Returns:
            ResultadoVuelo con el mensaje final, pasos y estadísticas.
        """
        self._asegurar_sistema()
        motor = Vuelo(
            proveedor=self.proveedor,
            tintero=self.tintero,
            plumas=self.plumas,
            manuscrito=None,   # ya inyectado por _asegurar_sistema()
            max_pasos=self.max_pasos,
        )
        return await motor.volar(mensaje)

    # ─── Conversación simple: dialogar ────────────────────────────────────────

    async def dialogar(self, mensaje: str) -> str:
        """
        Conversación directa sin herramientas.

        Más ligero que volar(): una sola llamada al LLM, sin ciclo ReAct.
        Ideal para chat conversacional donde no se necesitan herramientas.

        Args:
            mensaje: El mensaje del usuario.

        Returns:
            La respuesta del Plumífero como string.
        """
        self._asegurar_sistema()
        self.tintero.escribir_usuario(mensaje)
        mensajes = self.tintero.leer_todo()
        respuesta = await self.proveedor.generar(mensajes=mensajes)
        texto = respuesta.contenido
        self.tintero.escribir_plumifero(texto)
        return texto

    # ─── Streaming ────────────────────────────────────────────────────────────

    async def dictar(self, mensaje: str) -> AsyncIterator[str]:
        """
        Streaming de la respuesta del Plumífero, chunk a chunk.

        Equivale a dialogar() pero devuelve un AsyncIterator para consumo
        en tiempo real (útil para CLIs y UIs que muestran el texto mientras llega).

        Args:
            mensaje: El mensaje del usuario.

        Yields:
            Fragmentos de texto conforme los produce el LLM.
        """
        self._asegurar_sistema()
        self.tintero.escribir_usuario(mensaje)
        mensajes = self.tintero.leer_todo()

        fragmentos: list[str] = []
        async for chunk in self.proveedor.generar_stream(mensajes):
            fragmentos.append(chunk)
            yield chunk

        texto_completo = "".join(fragmentos)
        self.tintero.escribir_plumifero(texto_completo)

    # ─── Gestión de plumas ────────────────────────────────────────────────────

    def emplumar(self, pluma: Pluma) -> "Plumifero":
        """
        Añade una Pluma al repertorio del Plumífero.

        Devuelve self para permitir encadenamiento:
            plumifero.emplumar(buscar).emplumar(calcular)
        """
        self._plumas[pluma.nombre] = pluma
        return self

    def desplumar(self, nombre: str) -> "Plumifero":
        """
        Elimina una Pluma por nombre. Si no existe, no hace nada.

        Devuelve self para encadenamiento.
        """
        self._plumas.pop(nombre, None)
        return self

    # ─── Memoria ──────────────────────────────────────────────────────────────

    def historia(self) -> list[dict[str, str]]:
        """
        Historial completo de la conversación en formato LLM.

        Devuelve todos los mensajes del tintero como lista de dicts
        {"role": ..., "content": ...}, igual que los recibe cualquier API de LLM.
        """
        return self.tintero.leer_todo()

    def reiniciar(self) -> "Plumifero":
        """
        Vacía la memoria: borra todos los mensajes y el resumen del tintero.

        El Plumífero conserva su personalidad (manuscrito) y herramientas,
        pero olvida toda la conversación anterior.

        Devuelve self para encadenamiento.
        """
        self.tintero.vaciar()
        return self

    # ─── Aliases poéticos ─────────────────────────────────────────────────────

    async def pensar(self, mensaje: str) -> str:
        """Alias poético de dialogar(). 'El plumífero se pone a pensar...'"""
        return await self.dialogar(mensaje)

    def recordar(self) -> list[dict[str, str]]:
        """Alias poético de historia()."""
        return self.historia()

    async def emprender_el_vuelo(self, mensaje: str) -> ResultadoVuelo:
        """Alias poético de volar(). 'El plumífero emprende el vuelo.'"""
        return await self.volar(mensaje)

    # ─── Helpers privados ─────────────────────────────────────────────────────

    def _asegurar_sistema(self) -> None:
        """
        Inyecta el prompt de sistema desde el Manuscrito si aún no está.

        Se llama al inicio de dialogar() y volar() para garantizar que el
        Plumífero tiene su personalidad cargada antes de hablar.
        Solo escribe una vez — las llamadas posteriores son no-ops.
        """
        if self.manuscrito and not self.tintero.leer_por_rol(RolMensaje.SISTEMA):
            self.tintero.escribir_sistema(self.manuscrito.a_prompt_sistema())

    # ─── Dunder ───────────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"Plumifero("
            f"nombre='{self.nombre}', "
            f"proveedor={self.proveedor.__class__.__name__}, "
            f"plumas={self.plumas_disponibles})"
        )

    def __str__(self) -> str:
        n_plumas = len(self._plumas)
        sufijo = f" con {n_plumas} pluma{'s' if n_plumas != 1 else ''}" if n_plumas else ""
        return f"🐓 {self.nombre}{sufijo} — {self.proveedor.__class__.__name__}"
