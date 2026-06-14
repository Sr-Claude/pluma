"""
Proveedor Anthropic: Claude Haiku, Sonnet, Opus y familia.

Usa la API REST de Anthropic directamente con httpx.
No requiere el paquete `anthropic` (aunque puede instalarse como extra).

Requiere la variable de entorno ANTHROPIC_API_KEY o pasarla explícitamente.

Nota sobre el formato de Anthropic:
- Los mensajes de sistema van en un campo `system` separado, no en `messages`.
- Las herramientas usan `input_schema` en vez de `parameters`.
- El streaming usa eventos SSE con `event:` y `data:` intercalados.
"""

from __future__ import annotations

import json
import os
from typing import Any, AsyncIterator

import httpx

from ..tipos import LlamadaHerramienta
from .base import Proveedor, RespuestaLLM

ANTHROPIC_API_VERSION = "2023-06-01"


class ProveedorAnthropic(Proveedor):
    """
    Proveedor para modelos Anthropic (Claude Haiku, Sonnet, Opus).

    Uso:

        proveedor = ProveedorAnthropic(modelo="claude-haiku-4-5-20251001")
        respuesta = await proveedor.generar([
            {"role": "user", "content": "¿Qué es un Plumífero?"}
        ])
    """

    URL_BASE = "https://api.anthropic.com/v1"
    TIMEOUT = 60.0
    MAX_TOKENS_DEFAULT = 4096

    def __init__(
        self,
        modelo: str = "claude-haiku-4-5-20251001",
        api_key: str | None = None,
        url_base: str | None = None,
        timeout: float | None = None,
        max_tokens: int | None = None,
        **opciones: Any,
    ) -> None:
        super().__init__(modelo=modelo, **opciones)
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        self.url_base = (url_base or self.URL_BASE).rstrip("/")
        self.timeout = timeout or self.TIMEOUT
        self.max_tokens = max_tokens or self.MAX_TOKENS_DEFAULT

    # ─── Implementación del contrato ──────────────────────────────────────────

    async def generar(
        self,
        mensajes: list[dict[str, str]],
        herramientas: list[dict[str, Any]] | None = None,
    ) -> RespuestaLLM:
        """
        Llama a POST /v1/messages de Anthropic.

        Diferencias clave con OpenAI:
        1. Los mensajes de sistema se extraen y van en campo `system`.
        2. Las herramientas usan `input_schema` (no `parameters`).
        3. El campo de tokens de salida se llama `max_tokens` (obligatorio).
        """
        mensajes_chat, sistema = self._separar_sistema(mensajes)

        payload: dict[str, Any] = {
            "model": self.modelo,
            "max_tokens": self.max_tokens,
            "messages": mensajes_chat,
        }

        if sistema:
            payload["system"] = sistema

        if herramientas:
            # Anthropic usa input_schema en lugar de parameters
            payload["tools"] = [
                {
                    "name": h["name"],
                    "description": h["description"],
                    "input_schema": h.get("parameters", h.get("input_schema", {})),
                }
                for h in herramientas
            ]

        async with httpx.AsyncClient(timeout=self.timeout) as cliente:
            respuesta = await cliente.post(
                f"{self.url_base}/messages",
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
        Streaming SSE desde Anthropic.

        Anthropic envía eventos tipados: content_block_delta con delta.text
        para el texto y message_stop para indicar el fin.
        """
        mensajes_chat, sistema = self._separar_sistema(mensajes)

        payload: dict[str, Any] = {
            "model": self.modelo,
            "max_tokens": self.max_tokens,
            "messages": mensajes_chat,
            "stream": True,
        }
        if sistema:
            payload["system"] = sistema

        async with httpx.AsyncClient(timeout=self.timeout) as cliente:
            async with cliente.stream(
                "POST",
                f"{self.url_base}/messages",
                headers=self._cabeceras(),
                json=payload,
            ) as respuesta:
                respuesta.raise_for_status()
                tipo_evento = ""
                async for linea in respuesta.aiter_lines():
                    linea = linea.strip()
                    if linea.startswith("event:"):
                        tipo_evento = linea[6:].strip()
                    elif linea.startswith("data:"):
                        if tipo_evento == "content_block_delta":
                            try:
                                datos = json.loads(linea[5:])
                                texto = datos.get("delta", {}).get("text", "")
                                if texto:
                                    yield texto
                            except json.JSONDecodeError:
                                pass
                        elif tipo_evento == "message_stop":
                            break

    def disponible(self) -> bool:
        """True si hay API key configurada."""
        return bool(self.api_key)

    # ─── Helpers ──────────────────────────────────────────────────────────────

    def _cabeceras(self) -> dict[str, str]:
        return {
            "x-api-key": self.api_key,
            "anthropic-version": ANTHROPIC_API_VERSION,
            "content-type": "application/json",
        }

    @staticmethod
    def _separar_sistema(
        mensajes: list[dict[str, str]],
    ) -> tuple[list[dict[str, str]], str]:
        """
        Anthropic requiere que el mensaje de sistema vaya en un campo `system`
        separado, no mezclado con los mensajes de chat.

        Extrae todos los mensajes de rol "system" y los concatena.
        Los mensajes restantes se devuelven como lista de chat.
        """
        sistema_partes: list[str] = []
        chat: list[dict[str, str]] = []

        for m in mensajes:
            if m.get("role") == "system":
                sistema_partes.append(m["content"])
            else:
                chat.append(m)

        return chat, "\n\n".join(sistema_partes)

    def _normalizar(self, datos: dict[str, Any]) -> RespuestaLLM:
        """Convierte la respuesta cruda de Anthropic al formato RespuestaLLM."""
        contenido_texto: list[str] = []
        llamadas: list[LlamadaHerramienta] = []

        for bloque in datos.get("content", []):
            tipo = bloque.get("type", "")
            if tipo == "text":
                contenido_texto.append(bloque.get("text", ""))
            elif tipo == "tool_use":
                llamadas.append(LlamadaHerramienta(
                    id=bloque.get("id", ""),
                    nombre=bloque.get("name", ""),
                    argumentos=bloque.get("input", {}),
                ))

        uso = datos.get("usage", {})
        return RespuestaLLM(
            contenido=" ".join(contenido_texto).strip(),
            llamadas=llamadas,
            tokens_entrada=uso.get("input_tokens", 0),
            tokens_salida=uso.get("output_tokens", 0),
        )
