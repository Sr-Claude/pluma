"""
Proveedor Ollama: LLMs locales, gratuitos y privados.

Ollama corre modelos como llama3, mistral, qwen, gemma y muchos más
en tu propia máquina. Sin API key, sin costo, sin enviar datos a la nube.

Instalación: https://ollama.com
Modelos:     ollama pull llama3.2

API usada: POST http://localhost:11434/api/chat
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

import httpx

from ..tipos import LlamadaHerramienta
from .base import Proveedor, RespuestaLLM


class ProveedorOllama(Proveedor):
    """
    Proveedor para modelos locales via Ollama.

    Usa la API REST de Ollama directamente con httpx.
    No requiere el paquete `ollama` (aunque puede instalarse como extra).

    Uso:

        proveedor = ProveedorOllama(modelo="llama3.2")
        respuesta = await proveedor.generar([
            {"role": "user", "content": "¿Qué es un Plumífero?"}
        ])
        print(respuesta.contenido)
    """

    URL_BASE = "http://localhost:11434"
    TIMEOUT = 120.0  # Ollama puede tardar en el primer token con modelos grandes

    def __init__(
        self,
        modelo: str = "llama3.2",
        url_base: str | None = None,
        timeout: float | None = None,
        **opciones: Any,
    ) -> None:
        super().__init__(modelo=modelo, **opciones)
        self.url_base = (url_base or self.URL_BASE).rstrip("/")
        self.timeout = timeout or self.TIMEOUT

    # ─── Implementación del contrato ──────────────────────────────────────────

    async def generar(
        self,
        mensajes: list[dict[str, str]],
        herramientas: list[dict[str, Any]] | None = None,
    ) -> RespuestaLLM:
        """
        Llama a POST /api/chat de Ollama y normaliza la respuesta.

        Ollama soporta tool calling desde la versión 0.3+ con modelos compatibles
        (llama3.1, mistral-nemo, qwen2.5...).
        """
        payload: dict[str, Any] = {
            "model": self.modelo,
            "messages": mensajes,
            "stream": False,
            "options": self.opciones,
        }

        if herramientas:
            payload["tools"] = herramientas

        async with httpx.AsyncClient(timeout=self.timeout) as cliente:
            respuesta = await cliente.post(
                f"{self.url_base}/api/chat",
                json=payload,
            )
            respuesta.raise_for_status()
            datos = respuesta.json()

        return self._normalizar(datos)

    async def generar_stream(
        self,
        mensajes: list[dict[str, str]],
    ) -> AsyncIterator[str]:
        """
        Streaming de tokens desde Ollama.

        Ollama envía líneas JSON separadas con `"done": false`
        hasta el último chunk con `"done": true`.
        """
        payload = {
            "model": self.modelo,
            "messages": mensajes,
            "stream": True,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as cliente:
            async with cliente.stream(
                "POST",
                f"{self.url_base}/api/chat",
                json=payload,
            ) as respuesta:
                respuesta.raise_for_status()
                async for linea in respuesta.aiter_lines():
                    if not linea.strip():
                        continue
                    try:
                        chunk = json.loads(linea)
                    except json.JSONDecodeError:
                        continue

                    contenido = chunk.get("message", {}).get("content", "")
                    if contenido:
                        yield contenido

                    if chunk.get("done", False):
                        break

    def disponible(self) -> bool:
        """
        Verifica si Ollama está corriendo comprobando el endpoint /api/tags.
        """
        try:
            respuesta = httpx.get(f"{self.url_base}/api/tags", timeout=3.0)
            return respuesta.status_code == 200
        except (httpx.ConnectError, httpx.TimeoutException):
            return False

    # ─── Normalización ────────────────────────────────────────────────────────

    def _normalizar(self, datos: dict[str, Any]) -> RespuestaLLM:
        """Convierte la respuesta cruda de Ollama al formato RespuestaLLM."""
        mensaje = datos.get("message", {})
        contenido: str = mensaje.get("content", "")
        llamadas: list[LlamadaHerramienta] = []

        # Ollama devuelve tool_calls dentro del mensaje
        for tc in mensaje.get("tool_calls", []):
            funcion = tc.get("function", {})
            argumentos = funcion.get("arguments", {})
            # Ollama puede devolver argumentos como string JSON o como dict
            if isinstance(argumentos, str):
                try:
                    argumentos = json.loads(argumentos)
                except json.JSONDecodeError:
                    argumentos = {}

            llamadas.append(LlamadaHerramienta(
                id=tc.get("id", ""),
                nombre=funcion.get("name", ""),
                argumentos=argumentos,
            ))

        # Tokens: Ollama los reporta en el nivel raíz
        tokens_entrada = datos.get("prompt_eval_count", 0)
        tokens_salida = datos.get("eval_count", 0)

        return RespuestaLLM(
            contenido=contenido,
            llamadas=llamadas,
            tokens_entrada=tokens_entrada,
            tokens_salida=tokens_salida,
        )

    async def listar_modelos(self) -> list[str]:
        """Lista los modelos disponibles en el servidor Ollama local."""
        async with httpx.AsyncClient(timeout=10.0) as cliente:
            r = await cliente.get(f"{self.url_base}/api/tags")
            r.raise_for_status()
            datos = r.json()
        return [m["name"] for m in datos.get("models", [])]
