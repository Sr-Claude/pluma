"""
Sistema de Plumas: las herramientas con las que el Plumífero escribe el mundo.

Así como una pluma física tiene una punta que deja tinta en el papel,
cada Pluma en el framework tiene una función que deja resultados en la conversación.

Una Pluma puede hacer cualquier cosa: buscar en internet, leer archivos,
ejecutar código, consultar bases de datos, llamar APIs...
Lo que la imaginación dicte y el Plumífero necesite.
"""

from __future__ import annotations

import asyncio
import inspect
from typing import Any, Callable, get_type_hints

from pydantic import BaseModel, ConfigDict, Field


# ─── Mapa de tipos Python → JSON Schema ──────────────────────────────────────

_TIPOS_JSON: dict[str, str] = {
    "str": "string",
    "int": "integer",
    "float": "number",
    "bool": "boolean",
    "list": "array",
    "dict": "object",
}


def _tipo_a_json(tipo: Any) -> str:
    """Convierte un tipo Python a su equivalente en JSON Schema."""
    nombre = getattr(tipo, "__name__", str(tipo))
    return _TIPOS_JSON.get(nombre, "string")


# ─── Pluma ───────────────────────────────────────────────────────────────────


class Pluma(BaseModel):
    """
    Una herramienta que el Plumífero puede invocar para interactuar con el mundo.

    Cada Pluma tiene:
    - Un nombre único que el LLM usa para invocarla
    - Una descripción que el LLM lee para saber cuándo usarla
    - Una función (síncrona o asíncrona) que se ejecuta cuando el LLM la llama
    - Un esquema de parámetros inferido automáticamente o definido a mano

    Uso básico:

        def buscar(query: str) -> str:
            \"\"\"Busca en internet y devuelve resultados.\"\"\"
            return f"Resultados para: {query}"

        pluma_buscar = Pluma.crear(
            nombre="buscar_en_internet",
            descripcion="Busca información actualizada en internet",
            funcion=buscar,
        )

        resultado = pluma_buscar(query="Python 3.12")
    """

    nombre: str = Field(description="Nombre único en snake_case, ej: 'buscar_en_internet'")
    descripcion: str = Field(description="Qué hace, cuándo usarla. El LLM lee esto para decidir.")
    parametros: dict[str, Any] = Field(
        default_factory=dict,
        description="Schema de parámetros. Se infiere automáticamente si no se pasa.",
    )
    es_async: bool = Field(default=False, description="True si la función es async def.")

    model_config = ConfigDict(arbitrary_types_allowed=True)

    # Campo excluido de serialización — Pydantic no lo serializa ni valida su tipo interno
    _funcion: Callable[..., Any] | None = None

    # ─── Construcción ─────────────────────────────────────────────────────────

    @classmethod
    def crear(
        cls,
        nombre: str,
        descripcion: str,
        funcion: Callable[..., Any],
        parametros: dict[str, Any] | None = None,
    ) -> "Pluma":
        """
        Crea una Pluma a partir de una función Python.

        Si no se pasan `parametros`, se infieren automáticamente desde
        los type hints y la firma de la función.

        Args:
            nombre:      Nombre único en snake_case.
            descripcion: Texto que el LLM lee para decidir cuándo invocar la pluma.
            funcion:     Función síncrona o async que ejecuta la acción.
            parametros:  Schema explícito. Si None, se infiere.

        Returns:
            Una Pluma lista para usar.
        """
        schema = parametros if parametros is not None else cls._inferir_parametros(funcion)
        es_async = inspect.iscoroutinefunction(funcion)

        pluma = cls(
            nombre=nombre,
            descripcion=descripcion,
            parametros=schema,
            es_async=es_async,
        )
        pluma._funcion = funcion
        return pluma

    @classmethod
    def desde_funcion(cls, funcion: Callable[..., Any]) -> "Pluma":
        """
        Atajo: crea una Pluma usando el nombre y docstring de la función.

        Útil para decorar funciones directamente:

            @Pluma.desde_funcion
            def mi_herramienta(x: int) -> str:
                \"\"\"Hace algo útil.\"\"\"
                ...
        """
        nombre = funcion.__name__
        descripcion = inspect.getdoc(funcion) or f"Ejecuta {nombre}"
        return cls.crear(nombre=nombre, descripcion=descripcion, funcion=funcion)

    # ─── Inferencia de parámetros ─────────────────────────────────────────────

    @staticmethod
    def _inferir_parametros(funcion: Callable[..., Any]) -> dict[str, Any]:
        """
        Infiere el schema de parámetros desde la firma y type hints de la función.

        Extrae nombre, tipo, si es requerido y la descripción de cada parámetro.
        Los parámetros sin tipo se asumen como `string`.
        """
        try:
            hints = get_type_hints(funcion)
        except Exception:
            hints = {}

        sig = inspect.signature(funcion)
        doc = inspect.getdoc(funcion) or ""

        # Intentar extraer descripciones de parámetros del docstring (formato Google)
        desc_params: dict[str, str] = {}
        en_args = False
        for linea in doc.splitlines():
            linea = linea.strip()
            if linea.lower() in ("args:", "arguments:", "parameters:", "params:"):
                en_args = True
                continue
            if en_args:
                if linea and not linea.startswith(" ") and linea.endswith(":"):
                    en_args = False
                    continue
                if ":" in linea:
                    param_nombre, _, param_desc = linea.partition(":")
                    desc_params[param_nombre.strip()] = param_desc.strip()

        parametros: dict[str, Any] = {}
        for param_nombre, param in sig.parameters.items():
            if param_nombre in ("self", "cls"):
                continue

            tipo = hints.get(param_nombre, str)
            tipo_json = _tipo_a_json(tipo)
            requerido = param.default is inspect.Parameter.empty
            descripcion = desc_params.get(param_nombre, f"Parámetro `{param_nombre}`")

            entrada: dict[str, Any] = {
                "tipo": tipo_json,
                "requerido": requerido,
                "descripcion": descripcion,
            }

            # Incluir valor por defecto si existe
            if not requerido:
                entrada["default"] = param.default

            parametros[param_nombre] = entrada

        return parametros

    # ─── Schema para LLMs ─────────────────────────────────────────────────────

    def a_esquema_llm(self) -> dict[str, Any]:
        """
        Genera el schema en formato OpenAI function calling.

        Compatible con OpenAI, Anthropic (tool_use) y Ollama.
        El motor de vuelo usa este método para enviar las herramientas al LLM.

        Returns:
            dict con estructura {"name", "description", "parameters"}.
        """
        propiedades: dict[str, Any] = {}
        requeridos: list[str] = []

        for nombre, info in self.parametros.items():
            prop: dict[str, Any] = {
                "type": info["tipo"],
                "description": info["descripcion"],
            }
            if "default" in info:
                prop["default"] = info["default"]

            propiedades[nombre] = prop

            if info.get("requerido", False):
                requeridos.append(nombre)

        return {
            "name": self.nombre,
            "description": self.descripcion,
            "parameters": {
                "type": "object",
                "properties": propiedades,
                "required": requeridos,
            },
        }

    def a_esquema_anthropic(self) -> dict[str, Any]:
        """
        Genera el schema en formato Anthropic tool_use (ligeramente distinto al de OpenAI).
        """
        base = self.a_esquema_llm()
        return {
            "name": base["name"],
            "description": base["description"],
            "input_schema": base["parameters"],
        }

    # ─── Ejecución ────────────────────────────────────────────────────────────

    def ejecutar(self, **kwargs: Any) -> Any:
        """
        Ejecuta la pluma de forma síncrona.

        Si la función subyacente es async, la ejecuta con asyncio.run().
        Si ya hay un event loop corriendo, usa run_until_complete().
        """
        if self._funcion is None:
            raise RuntimeError(f"La pluma '{self.nombre}' no tiene función asignada.")

        if not self.es_async:
            return self._funcion(**kwargs)

        # Manejo de event loop: puede que ya haya uno activo (ej: Jupyter)
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            # En entornos con event loop activo (notebooks, frameworks web)
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(asyncio.run, self._funcion(**kwargs))
                return future.result()
        else:
            return asyncio.run(self._funcion(**kwargs))

    async def ejecutar_async(self, **kwargs: Any) -> Any:
        """
        Ejecuta la pluma de forma asíncrona (await-able).

        Preferir este método dentro del motor de vuelo async.
        """
        if self._funcion is None:
            raise RuntimeError(f"La pluma '{self.nombre}' no tiene función asignada.")

        if self.es_async:
            return await self._funcion(**kwargs)
        return self._funcion(**kwargs)

    # ─── API poética ──────────────────────────────────────────────────────────

    def trazar(self, **kwargs: Any) -> Any:
        """Alias poético de ejecutar(). 'Trazar con la pluma.'"""
        return self.ejecutar(**kwargs)

    async def trazar_async(self, **kwargs: Any) -> Any:
        """Alias poético de ejecutar_async()."""
        return await self.ejecutar_async(**kwargs)

    # ─── Dunder ───────────────────────────────────────────────────────────────

    def __call__(self, **kwargs: Any) -> Any:
        """Permite usar la pluma como función: pluma(query='Python')."""
        return self.ejecutar(**kwargs)

    def __repr__(self) -> str:
        params = list(self.parametros.keys())
        return f"Pluma(nombre='{self.nombre}', parámetros={params})"

    def __str__(self) -> str:
        return f"🪶 {self.nombre}: {self.descripcion}"
