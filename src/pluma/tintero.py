"""
El Tintero: donde el Plumífero moja su pluma para recordar.

Cada conversación deja tinta en el tintero. Con el tiempo, la tinta
se puede secar (resumir) para liberar espacio, o vaciar por completo
para comenzar una nueva conversación desde cero.

El Tintero es la memoria episódica del Plumífero: guarda quién dijo qué,
cuándo lo dijo, y en qué orden. Sin tintero, el Plumífero no recuerda
nada de lo que pasó antes del último mensaje.
"""

from __future__ import annotations

from typing import Callable, Iterator

from pydantic import BaseModel, ConfigDict, Field

from .tipos import Mensaje, RolMensaje


class Tintero(BaseModel):
    """
    Memoria de conversación del Plumífero.

    Guarda todos los mensajes intercambiados y permite gestionar
    el contexto: limitar la ventana de memoria, resumir mensajes
    antiguos (secar la tinta) o reiniciar la conversación (vaciar).

    Uso básico:

        tintero = Tintero()
        tintero.escribir(RolMensaje.USUARIO, "Hola, ¿cómo estás?")
        tintero.escribir(RolMensaje.PLUMIFERO, "¡Muy bien, gracias!")

        contexto = tintero.leer_todo()  # lista de dicts para enviar al LLM
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    mensajes: list[Mensaje] = Field(default_factory=list)
    max_mensajes: int = Field(
        default=100,
        ge=4,
        description="Límite de mensajes antes de secar la tinta automáticamente.",
    )
    resumen: str | None = Field(
        default=None,
        description="Resumen comprimido de mensajes anteriores al recorte.",
    )

    # ─── Escritura ────────────────────────────────────────────────────────────

    def escribir(self, rol: RolMensaje, contenido: str, **metadata: object) -> Mensaje:
        """
        Escribe un nuevo mensaje en el tintero.

        Args:
            rol:      Quién habla (RolMensaje.USUARIO, PLUMIFERO, SISTEMA, HERRAMIENTA).
            contenido: El texto del mensaje.
            **metadata: Pares clave-valor adicionales almacenados en el mensaje.

        Returns:
            El Mensaje recién creado.
        """
        mensaje = Mensaje(rol=rol, contenido=contenido, metadata=dict(metadata))
        self.mensajes.append(mensaje)
        self._recortar_si_necesario()
        return mensaje

    def escribir_sistema(self, contenido: str) -> Mensaje:
        """Atajo: escribe un mensaje de sistema."""
        return self.escribir(RolMensaje.SISTEMA, contenido)

    def escribir_usuario(self, contenido: str) -> Mensaje:
        """Atajo: escribe un mensaje del usuario."""
        return self.escribir(RolMensaje.USUARIO, contenido)

    def escribir_plumifero(self, contenido: str) -> Mensaje:
        """Atajo: escribe un mensaje del Plumífero (asistente)."""
        return self.escribir(RolMensaje.PLUMIFERO, contenido)

    def escribir_herramienta(self, nombre: str, resultado: str) -> Mensaje:
        """
        Atajo: escribe el resultado de ejecutar una Pluma.

        Incluye el nombre de la herramienta en metadata para trazabilidad.
        """
        return self.escribir(
            RolMensaje.HERRAMIENTA,
            f"[Resultado de '{nombre}']: {resultado}",
            herramienta=nombre,
        )

    # ─── Lectura ──────────────────────────────────────────────────────────────

    def leer_ultimo(self) -> Mensaje | None:
        """Lee el último mensaje escrito. Devuelve None si el tintero está vacío."""
        return self.mensajes[-1] if self.mensajes else None

    def leer_por_rol(self, rol: RolMensaje) -> list[Mensaje]:
        """Devuelve todos los mensajes de un rol específico."""
        return [m for m in self.mensajes if m.rol == rol]

    def leer_todo(self, incluir_resumen: bool = True) -> list[dict[str, str]]:
        """
        Lee todos los mensajes en formato compatible con APIs de LLM.

        Si existe un resumen de mensajes anteriores, lo inyecta como
        mensaje de sistema al inicio del contexto.

        Args:
            incluir_resumen: Si True, añade el resumen al inicio como mensaje de sistema.

        Returns:
            Lista de dicts {"role": ..., "content": ...} listos para enviar al LLM.
        """
        resultado: list[dict[str, str]] = []

        if incluir_resumen and self.resumen:
            resultado.append({
                "role": "system",
                "content": f"[Resumen de la conversación anterior]:\n{self.resumen}",
            })

        for mensaje in self.mensajes:
            resultado.append(mensaje.a_dict())

        return resultado

    def leer_ventana(self, n: int, incluir_resumen: bool = True) -> list[dict[str, str]]:
        """
        Lee solo los últimos `n` mensajes (ventana de contexto reducida).

        Útil para modelos con contexto limitado o para reducir costos.

        Args:
            n:               Número de mensajes recientes a incluir.
            incluir_resumen: Si True, añade el resumen al inicio.
        """
        resultado: list[dict[str, str]] = []

        if incluir_resumen and self.resumen:
            resultado.append({
                "role": "system",
                "content": f"[Resumen de la conversación anterior]:\n{self.resumen}",
            })

        for mensaje in self.mensajes[-n:]:
            resultado.append(mensaje.a_dict())

        return resultado

    # ─── Gestión de memoria ───────────────────────────────────────────────────

    def secar(
        self,
        funcion_resumen: Callable[[list[Mensaje]], str] | None = None,
    ) -> str:
        """
        Seca la tinta antigua: resume los mensajes más viejos para liberar espacio.

        Conserva la segunda mitad de los mensajes (los más recientes) y resume
        la primera mitad. Si se pasa `funcion_resumen`, se usa para generar el
        resumen; si no, se usa un truncamiento simple.

        Args:
            funcion_resumen: Función opcional que recibe lista de Mensajes y devuelve str.

        Returns:
            Mensaje describiendo cuántos mensajes fueron resumidos.
        """
        if len(self.mensajes) == 0:
            return "El tintero está vacío, no hay nada que secar."

        punto_corte = len(self.mensajes) // 2
        mensajes_viejos = self.mensajes[:punto_corte]
        self.mensajes = self.mensajes[punto_corte:]

        if funcion_resumen is not None:
            nuevo_resumen = funcion_resumen(mensajes_viejos)
        else:
            nuevo_resumen = self._resumir_simple(mensajes_viejos)

        # Encadenar resúmenes si ya había uno previo
        if self.resumen:
            self.resumen = f"{self.resumen}\n\n[Resumen adicional]:\n{nuevo_resumen}"
        else:
            self.resumen = nuevo_resumen

        return f"Tinta secada: {len(mensajes_viejos)} mensajes resumidos, {len(self.mensajes)} conservados."

    def vaciar(self) -> None:
        """
        Vacía completamente el tintero: borra mensajes y resumen.

        Úsalo para iniciar una conversación completamente nueva.
        """
        self.mensajes.clear()
        self.resumen = None

    def clonar(self) -> "Tintero":
        """Devuelve una copia independiente del tintero actual."""
        return Tintero(
            mensajes=list(self.mensajes),
            max_mensajes=self.max_mensajes,
            resumen=self.resumen,
        )

    # ─── Helpers internos ─────────────────────────────────────────────────────

    def _recortar_si_necesario(self) -> None:
        """Llama a secar() automáticamente si se supera max_mensajes."""
        if len(self.mensajes) > self.max_mensajes:
            self.secar()

    @staticmethod
    def _resumir_simple(mensajes: list[Mensaje]) -> str:
        """
        Resumen básico sin LLM: concatena rol + primeros 200 chars de cada mensaje.
        Suficiente para mantener contexto cuando no hay modelo de resumen disponible.
        """
        lineas = []
        for m in mensajes:
            extracto = m.contenido[:200].replace("\n", " ")
            if len(m.contenido) > 200:
                extracto += "..."
            lineas.append(f"[{m.rol.value}]: {extracto}")
        return "\n".join(lineas)

    # ─── Dunder ───────────────────────────────────────────────────────────────

    def __len__(self) -> int:
        return len(self.mensajes)

    def __iter__(self) -> Iterator[Mensaje]:
        return iter(self.mensajes)

    def __bool__(self) -> bool:
        return len(self.mensajes) > 0

    def __str__(self) -> str:
        resumen_str = "con resumen" if self.resumen else "sin resumen"
        return f"Tintero({len(self)} mensajes, {resumen_str}, max={self.max_mensajes})"

    def __repr__(self) -> str:
        return self.__str__()
