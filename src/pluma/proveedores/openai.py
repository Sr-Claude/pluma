"""
Proveedor OpenAI: GPT-4o, GPT-4o-mini y familia.

Usa la API REST de OpenAI directamente con httpx.
No requiere el paquete `openai` (aunque puede instalarse como extra).

Requiere la variable de entorno OPENAI_API_KEY o pasarla explícitamente.
"""

from __future__ import annotations

import json
import os
from typing import Any, AsyncIterator

import httpx

from ..tipos import LlamadaHerramienta
from .base import Proveedor, RespuestaLLM


class ProveedorOpenAI(Proveedor):
    """
    Proveedor para modelos OpenAI (GPT-4o, GPT-4o-mini, o1...).

    Uso:

        proveedor = ProveedorOpenAI(modelo="gpt-4o-mini")
        respuesta = await proveedor.generar([
            {"role": "user", "content": "Hola, soy un Plumífero"}
        ])
    """

    URL_BASE = "https://api.openai.com/v1"
    TIMEOUT = 60.0

    def __init__(
        self,
        modelo: str = "gpt-4o-mini",
        api_key: str | None = None,
        url_base: str | None = None,
        timeout: float | None = None,
        **opciones: Any,
    ) -> None:
        super().__init__(modelo=modelo, **opciones)
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.url_base = (url_base or self.URL_BASE).rstrip("/")
        self.timeout = timeout or self.TIMEOUT

    # ─── Implementación del contrato ──────────────────────────────────────────

    async def generar(
        self,
        mensajes: list[dict[str, str]],
        herramientas: list[dict[str, Any]] | None = None,
    ) -> RespuestaLLM:
        """
        Llama a POST /v1/chat/completions de OpenAI.
        """
        payload: dict[str, Any] = {
            "model": self.modelo,
            "messages": mensajes,
            **{k: v for k, v in self.opciones.items() if k not in ("api_key",)},
        }

        if herramientas:
            payload["tools"] = [
                {"type": "function", "function": h} for h in herramientas
            ]
            payload["tool_choice"] = "auto"

        async with httpx.AsyncClient(timeout=self.timeout) as cliente:
            respuesta = await cliente.post(
                f"{self.url_base}/chat/completions",
                headers=self._cabeceras(),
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
        Streaming SSE desde OpenAI.

        OpenAI envía líneas `data: {...}` con chunks de delta.content.
        Termina con `data: [DONE]`.
        """
        payload = {
            "model": self.modelo,
            "messages": mensajes,
            "stream": True,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as cliente:
            async with cliente.stream(
                "POST",
                f"{self.url_base}/chat/completions",
                headers=self._cabeceras(),
                json=payload,
            ) as respuesta:
                respuesta.raise_for_status()
                async for linea in respuesta.aiter_lines():
                    if not linea.startswith("data: "):
                        continue
                    payload_str = linea[6:]
                    if payload_str.strip() == "[DONE]":
                        break
                    try:
                        chunk = json.loads(payload_str)
                    except json.JSONDecodeError:
                        continue

                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    contenido = delta.get("content", "")
                    if contenido:
                        yield contenido

    def disponible(self) -> bool:
        """True si hay API key configurada."""
        return bool(self.api_key)

    # ─── Helpers ──────────────────────────────────────────────────────────────

    def _cabeceras(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _normalizar(self, datos: dict[str, Any]) -> RespuestaLLM:
        """Convierte la respuesta cruda de OpenAI al formato RespuestaLLM."""
        eleccion = datos.get("choices", [{}])[0]
        mensaje = eleccion.get("message", {})
        contenido: str = mensaje.get("content", "") or ""
        llamadas: list[LlamadaHerramienta] = []

        for tc in mensaje.get("tool_calls", []) or []:
            funcion = tc.get("function", {})
            argumentos_str = funcion.get("arguments", "{}")
            try:
                argumentos = json.loads(argumentos_str)
            except json.JSONDecodeError:
                argumentos = {}

            llamadas.append(LlamadaHerramienta(
                id=tc.get("id", ""),
                nombre=funcion.get("name", ""),
                argumentos=argumentos,
            ))

        uso = datos.get("usage", {})
        return RespuestaLLM(
            contenido=contenido,
            llamadas=llamadas,
            tokens_entrada=uso.get("prompt_tokens", 0),
            tokens_salida=uso.get("completion_tokens", 0),
        )
