"""
Tests del Sprint 4: proveedores de LLM.

Se usan mocks de httpx para simular respuestas de APIs sin necesitar
servidores reales. Cada test verifica la normalización de respuestas
y el comportamiento ante errores.
"""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from pluma.proveedores import RespuestaLLM, crear_proveedor
from pluma.proveedores.anthropic import ProveedorAnthropic
from pluma.proveedores.base import Proveedor
from pluma.proveedores.ollama import ProveedorOllama
from pluma.proveedores.openai import ProveedorOpenAI
from pluma.tipos import LlamadaHerramienta


# ─── Fixtures de respuestas mock ─────────────────────────────────────────────

RESPUESTA_OLLAMA_TEXTO = {
    "model": "llama3.2",
    "message": {"role": "assistant", "content": "Soy un Plumífero.", "tool_calls": []},
    "done": True,
    "prompt_eval_count": 20,
    "eval_count": 8,
}

RESPUESTA_OLLAMA_TOOL = {
    "model": "llama3.2",
    "message": {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": "call_1",
                "function": {
                    "name": "buscar_en_internet",
                    "arguments": {"query": "Python 3.14"},
                },
            }
        ],
    },
    "done": True,
    "prompt_eval_count": 30,
    "eval_count": 15,
}

RESPUESTA_OPENAI_TEXTO = {
    "choices": [
        {
            "message": {"role": "assistant", "content": "Hola desde OpenAI.", "tool_calls": None},
            "finish_reason": "stop",
        }
    ],
    "usage": {"prompt_tokens": 25, "completion_tokens": 6},
}

RESPUESTA_OPENAI_TOOL = {
    "choices": [
        {
            "message": {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_abc",
                        "type": "function",
                        "function": {
                            "name": "calcular",
                            "arguments": '{"a": 2, "b": 3}',
                        },
                    }
                ],
            },
            "finish_reason": "tool_calls",
        }
    ],
    "usage": {"prompt_tokens": 40, "completion_tokens": 20},
}

RESPUESTA_ANTHROPIC_TEXTO = {
    "content": [{"type": "text", "text": "Hola desde Anthropic."}],
    "usage": {"input_tokens": 30, "output_tokens": 7},
}

RESPUESTA_ANTHROPIC_TOOL = {
    "content": [
        {"type": "text", "text": "Voy a buscar eso."},
        {
            "type": "tool_use",
            "id": "toolu_01",
            "name": "buscar_en_internet",
            "input": {"query": "Plumífero framework"},
        },
    ],
    "usage": {"input_tokens": 50, "output_tokens": 25},
}


# ─── RespuestaLLM ─────────────────────────────────────────────────────────────


class TestRespuestaLLM:
    def test_tokens_totales(self):
        r = RespuestaLLM(contenido="hola", tokens_entrada=10, tokens_salida=5)
        assert r.tokens_totales == 15

    def test_quiere_usar_herramienta_false(self):
        r = RespuestaLLM(contenido="texto simple")
        assert r.quiere_usar_herramienta is False

    def test_quiere_usar_herramienta_true(self):
        r = RespuestaLLM(
            contenido="",
            llamadas=[LlamadaHerramienta(nombre="buscar")],
        )
        assert r.quiere_usar_herramienta is True

    def test_llamadas_defecto_lista_vacia(self):
        r = RespuestaLLM(contenido="x")
        assert r.llamadas == []

    def test_repr(self):
        r = RespuestaLLM(contenido="respuesta de prueba", tokens_entrada=5, tokens_salida=3)
        assert "RespuestaLLM" in repr(r)
        assert "8" in repr(r)  # tokens totales


# ─── Proveedor base ───────────────────────────────────────────────────────────


class TestProveedorBase:
    def test_no_se_puede_instanciar_directamente(self):
        with pytest.raises(TypeError):
            Proveedor(modelo="test")  # type: ignore

    def test_repr_en_subclase(self):
        p = ProveedorOllama()
        assert "ProveedorOllama" in repr(p)
        assert "llama3.2" in repr(p)


# ─── ProveedorOllama ──────────────────────────────────────────────────────────


class TestProveedorOllama:
    def setup_method(self):
        self.proveedor = ProveedorOllama(modelo="llama3.2")

    def test_modelo_por_defecto(self):
        p = ProveedorOllama()
        assert p.modelo == "llama3.2"

    def test_url_base_personalizada(self):
        p = ProveedorOllama(url_base="http://192.168.1.10:11434")
        assert p.url_base == "http://192.168.1.10:11434"

    def test_url_base_quita_slash_final(self):
        p = ProveedorOllama(url_base="http://localhost:11434/")
        assert not p.url_base.endswith("/")

    @pytest.mark.asyncio
    async def test_generar_texto(self):
        mock_response = MagicMock()
        mock_response.json.return_value = RESPUESTA_OLLAMA_TEXTO
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            resultado = await self.proveedor.generar(
                [{"role": "user", "content": "¿Qué eres?"}]
            )

        assert resultado.contenido == "Soy un Plumífero."
        assert resultado.tokens_entrada == 20
        assert resultado.tokens_salida == 8
        assert resultado.quiere_usar_herramienta is False

    @pytest.mark.asyncio
    async def test_generar_con_tool_call(self):
        mock_response = MagicMock()
        mock_response.json.return_value = RESPUESTA_OLLAMA_TOOL
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            resultado = await self.proveedor.generar(
                [{"role": "user", "content": "Busca Python 3.14"}],
                herramientas=[{"name": "buscar_en_internet", "description": "...", "parameters": {}}],
            )

        assert resultado.quiere_usar_herramienta is True
        assert resultado.llamadas[0].nombre == "buscar_en_internet"
        assert resultado.llamadas[0].argumentos["query"] == "Python 3.14"

    @pytest.mark.asyncio
    async def test_generar_tool_call_argumentos_como_string(self):
        """Ollama a veces devuelve arguments como string JSON, no dict."""
        respuesta_str_args = {
            "model": "llama3.2",
            "message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": "tc1",
                        "function": {
                            "name": "calcular",
                            "arguments": '{"x": 42}',
                        },
                    }
                ],
            },
            "done": True,
            "prompt_eval_count": 10,
            "eval_count": 5,
        }

        mock_response = MagicMock()
        mock_response.json.return_value = respuesta_str_args
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            resultado = await self.proveedor.generar([{"role": "user", "content": ""}])

        assert resultado.llamadas[0].argumentos["x"] == 42

    def test_disponible_true(self):
        mock_response = MagicMock()
        mock_response.status_code = 200

        with patch("httpx.get", return_value=mock_response):
            assert self.proveedor.disponible() is True

    def test_disponible_false_sin_servidor(self):
        import httpx as _httpx

        with patch("httpx.get", side_effect=_httpx.ConnectError("no hay servidor")):
            assert self.proveedor.disponible() is False

    def test_disponible_false_timeout(self):
        import httpx as _httpx

        with patch("httpx.get", side_effect=_httpx.TimeoutException("timeout")):
            assert self.proveedor.disponible() is False


# ─── ProveedorOpenAI ──────────────────────────────────────────────────────────


class TestProveedorOpenAI:
    def setup_method(self):
        self.proveedor = ProveedorOpenAI(modelo="gpt-4o-mini", api_key="sk-test-123")

    def test_modelo_por_defecto(self):
        p = ProveedorOpenAI(api_key="sk-x")
        assert p.modelo == "gpt-4o-mini"

    def test_api_key_desde_parametro(self):
        p = ProveedorOpenAI(api_key="sk-test")
        assert p.api_key == "sk-test"

    def test_api_key_desde_env(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "sk-env-key")
        p = ProveedorOpenAI()
        assert p.api_key == "sk-env-key"

    def test_disponible_con_key(self):
        assert self.proveedor.disponible() is True

    def test_disponible_sin_key(self):
        p = ProveedorOpenAI(api_key="")
        assert p.disponible() is False

    @pytest.mark.asyncio
    async def test_generar_texto(self):
        mock_response = MagicMock()
        mock_response.json.return_value = RESPUESTA_OPENAI_TEXTO
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            resultado = await self.proveedor.generar(
                [{"role": "user", "content": "Hola"}]
            )

        assert resultado.contenido == "Hola desde OpenAI."
        assert resultado.tokens_entrada == 25
        assert resultado.tokens_salida == 6
        assert not resultado.quiere_usar_herramienta

    @pytest.mark.asyncio
    async def test_generar_con_tool_call(self):
        mock_response = MagicMock()
        mock_response.json.return_value = RESPUESTA_OPENAI_TOOL
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            resultado = await self.proveedor.generar(
                [{"role": "user", "content": "Calcula 2+3"}],
                herramientas=[{"name": "calcular", "description": "...", "parameters": {}}],
            )

        assert resultado.quiere_usar_herramienta is True
        llamada = resultado.llamadas[0]
        assert llamada.nombre == "calcular"
        assert llamada.argumentos == {"a": 2, "b": 3}
        assert llamada.id == "call_abc"

    @pytest.mark.asyncio
    async def test_generar_herramientas_en_payload(self):
        """Verifica que las herramientas se envían con formato OpenAI correcto."""
        mock_response = MagicMock()
        mock_response.json.return_value = RESPUESTA_OPENAI_TEXTO
        mock_response.raise_for_status = MagicMock()

        mock_post = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = mock_post
            await self.proveedor.generar(
                [{"role": "user", "content": "usa herramienta"}],
                herramientas=[{"name": "mi_pluma", "description": "hace algo", "parameters": {}}],
            )

        payload_enviado = mock_post.call_args.kwargs["json"]
        assert "tools" in payload_enviado
        assert payload_enviado["tools"][0]["type"] == "function"
        assert payload_enviado["tools"][0]["function"]["name"] == "mi_pluma"

    def test_cabeceras_incluyen_bearer(self):
        cabeceras = self.proveedor._cabeceras()
        assert cabeceras["Authorization"] == "Bearer sk-test-123"

    def test_normalizar_content_none(self):
        """OpenAI devuelve content=null cuando hay tool_calls."""
        datos = {
            "choices": [{"message": {"content": None, "tool_calls": []}}],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0},
        }
        resultado = self.proveedor._normalizar(datos)
        assert resultado.contenido == ""


# ─── ProveedorAnthropic ───────────────────────────────────────────────────────


class TestProveedorAnthropic:
    def setup_method(self):
        self.proveedor = ProveedorAnthropic(
            modelo="claude-haiku-4-5-20251001",
            api_key="sk-ant-test",
        )

    def test_modelo_por_defecto(self):
        p = ProveedorAnthropic(api_key="x")
        assert "claude" in p.modelo

    def test_api_key_desde_env(self, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-env")
        p = ProveedorAnthropic()
        assert p.api_key == "sk-ant-env"

    def test_disponible_con_key(self):
        assert self.proveedor.disponible() is True

    def test_disponible_sin_key(self):
        p = ProveedorAnthropic(api_key="")
        assert p.disponible() is False

    def test_separar_sistema_extrae_system(self):
        mensajes = [
            {"role": "system", "content": "Eres un gallo"},
            {"role": "user", "content": "Hola"},
        ]
        chat, sistema = ProveedorAnthropic._separar_sistema(mensajes)
        assert len(chat) == 1
        assert chat[0]["role"] == "user"
        assert "gallo" in sistema

    def test_separar_sistema_multiples_system(self):
        mensajes = [
            {"role": "system", "content": "Parte 1"},
            {"role": "system", "content": "Parte 2"},
            {"role": "user", "content": "pregunta"},
        ]
        chat, sistema = ProveedorAnthropic._separar_sistema(mensajes)
        assert "Parte 1" in sistema
        assert "Parte 2" in sistema
        assert len(chat) == 1

    def test_separar_sistema_sin_system(self):
        mensajes = [{"role": "user", "content": "hola"}]
        chat, sistema = ProveedorAnthropic._separar_sistema(mensajes)
        assert sistema == ""
        assert len(chat) == 1

    @pytest.mark.asyncio
    async def test_generar_texto(self):
        mock_response = MagicMock()
        mock_response.json.return_value = RESPUESTA_ANTHROPIC_TEXTO
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            resultado = await self.proveedor.generar(
                [{"role": "user", "content": "Hola"}]
            )

        assert resultado.contenido == "Hola desde Anthropic."
        assert resultado.tokens_entrada == 30
        assert resultado.tokens_salida == 7

    @pytest.mark.asyncio
    async def test_generar_con_tool_call(self):
        mock_response = MagicMock()
        mock_response.json.return_value = RESPUESTA_ANTHROPIC_TOOL
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            resultado = await self.proveedor.generar(
                [{"role": "user", "content": "Busca Plumífero"}],
                herramientas=[{
                    "name": "buscar_en_internet",
                    "description": "busca",
                    "parameters": {"type": "object", "properties": {}},
                }],
            )

        assert resultado.quiere_usar_herramienta is True
        assert "Voy a buscar" in resultado.contenido
        llamada = resultado.llamadas[0]
        assert llamada.nombre == "buscar_en_internet"
        assert llamada.argumentos["query"] == "Plumífero framework"
        assert llamada.id == "toolu_01"

    @pytest.mark.asyncio
    async def test_generar_sistema_se_separa(self):
        """Verifica que el sistema se envía en campo `system`, no en messages."""
        mock_response = MagicMock()
        mock_response.json.return_value = RESPUESTA_ANTHROPIC_TEXTO
        mock_response.raise_for_status = MagicMock()

        mock_post = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = mock_post
            await self.proveedor.generar(
                [
                    {"role": "system", "content": "Eres Don Pío"},
                    {"role": "user", "content": "hola"},
                ]
            )

        payload_enviado = mock_post.call_args.kwargs["json"]
        assert payload_enviado["system"] == "Eres Don Pío"
        # El mensaje system no debe estar en messages
        for m in payload_enviado["messages"]:
            assert m["role"] != "system"

    @pytest.mark.asyncio
    async def test_herramientas_usan_input_schema(self):
        """Anthropic requiere input_schema en lugar de parameters."""
        mock_response = MagicMock()
        mock_response.json.return_value = RESPUESTA_ANTHROPIC_TEXTO
        mock_response.raise_for_status = MagicMock()

        mock_post = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = mock_post
            await self.proveedor.generar(
                [{"role": "user", "content": "usa herramienta"}],
                herramientas=[{
                    "name": "mi_pluma",
                    "description": "hace algo",
                    "parameters": {"type": "object", "properties": {"x": {"type": "string"}}},
                }],
            )

        payload = mock_post.call_args.kwargs["json"]
        herramienta = payload["tools"][0]
        assert "input_schema" in herramienta
        assert "parameters" not in herramienta

    def test_cabeceras_incluyen_api_key(self):
        cabeceras = self.proveedor._cabeceras()
        assert cabeceras["x-api-key"] == "sk-ant-test"
        assert "anthropic-version" in cabeceras

    def test_max_tokens_defecto(self):
        p = ProveedorAnthropic(api_key="x")
        assert p.max_tokens == ProveedorAnthropic.MAX_TOKENS_DEFAULT

    def test_max_tokens_personalizable(self):
        p = ProveedorAnthropic(api_key="x", max_tokens=1024)
        assert p.max_tokens == 1024


# ─── Factory crear_proveedor ──────────────────────────────────────────────────


class TestCrearProveedor:
    def test_ollama(self):
        p = crear_proveedor("ollama", modelo="mistral")
        assert isinstance(p, ProveedorOllama)
        assert p.modelo == "mistral"

    def test_openai(self):
        p = crear_proveedor("openai", modelo="gpt-4o", api_key="sk-test")
        assert isinstance(p, ProveedorOpenAI)
        assert p.modelo == "gpt-4o"

    def test_openai_alias_gpt(self):
        p = crear_proveedor("gpt", api_key="sk-x")
        assert isinstance(p, ProveedorOpenAI)

    def test_anthropic(self):
        p = crear_proveedor("anthropic", api_key="sk-ant-x")
        assert isinstance(p, ProveedorAnthropic)

    def test_anthropic_alias_claude(self):
        p = crear_proveedor("claude", api_key="sk-ant-x")
        assert isinstance(p, ProveedorAnthropic)

    def test_ollama_modelo_por_defecto(self):
        p = crear_proveedor("ollama")
        assert p.modelo == "llama3.2"

    def test_tipo_desconocido_lanza_error(self):
        with pytest.raises(ValueError, match="desconocido"):
            crear_proveedor("gemini")

    def test_tipo_case_insensitive(self):
        p = crear_proveedor("OLLAMA")
        assert isinstance(p, ProveedorOllama)

    def test_opciones_se_pasan(self):
        p = crear_proveedor("ollama", timeout=30.0)
        assert p.timeout == 30.0
