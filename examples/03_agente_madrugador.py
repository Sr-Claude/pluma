"""
Ejemplo 03: El Madrugador en acción — ReAct completo con múltiples herramientas.

Muestra:
- crear_madrugador(): agente de automatización con 6 herramientas
- Ciclo ReAct multi-paso: el agente razona, actúa y observa
- Streaming con dictar(): salida en tiempo real
- Tintero compartido entre dialogar() y volar()
- Manuscrito personalizado con con_conocimiento() / con_restriccion()

Ejecuta con:
    python examples/03_agente_madrugador.py
"""

import asyncio

from pluma.manuscrito import MANUSCRITO_MADRUGADOR
from pluma.predefinidos import crear_madrugador
from pluma.predefinidos.plumas import pluma_datetime, pluma_listar_directorio, pluma_python
from pluma.proveedores.ollama import ProveedorOllama


async def main() -> None:
    proveedor = ProveedorOllama(modelo="llama3.2")

    # ── Manuscrito personalizado: el Madrugador mejorado ─────────────────
    manuscrito_custom = MANUSCRITO_MADRUGADOR.con_conocimiento(
        "Análisis de datos con pandas y numpy"
    ).con_restriccion(
        "No instales paquetes de terceros sin pedir confirmación"
    )

    agente = crear_madrugador(proveedor)
    agente.manuscrito = manuscrito_custom  # reemplazar manuscrito

    print("=" * 60)
    print(f"  {agente}")
    print(f"  Herramientas ({len(agente.plumas)}): {agente.plumas_disponibles}")
    print("=" * 60)

    # ── DEMO 1: Tarea simple con una herramienta ──────────────────────────
    print("\n--- Demo 1: ¿Qué hora es? (una herramienta) ---\n")

    resultado = await agente.volar("¿Qué fecha y hora es ahora mismo?")
    print(f"Respuesta: {resultado.mensaje_final}")
    print(f"Pasos: {len(resultado.pasos)}")

    # ── DEMO 2: Tarea multi-paso ──────────────────────────────────────────
    print("\n--- Demo 2: Análisis del directorio (multi-paso) ---\n")

    agente.reiniciar()
    resultado = await agente.volar(
        "1) Lista el contenido del directorio actual. "
        "2) Luego cuéntame cuántos archivos .py hay. "
        "3) Por último, dime la fecha de hoy."
    )

    print("Pasos ejecutados:")
    for paso in resultado.pasos:
        if paso.accion:
            print(f"  → {paso.accion}")
        if paso.pensamiento and not paso.accion:
            print(f"  💭 {paso.pensamiento[:80]}...")

    print(f"\nRespuesta final:\n{resultado.mensaje_final}")

    # ── DEMO 3: Streaming en tiempo real ─────────────────────────────────
    print("\n--- Demo 3: Streaming (dictar) ---\n")

    agente.reiniciar()
    print("El Madrugador: ", end="", flush=True)
    async for chunk in agente.dictar(
        "Dame tres consejos para escribir scripts de Python más limpios."
    ):
        print(chunk, end="", flush=True)
    print("\n")

    # ── DEMO 4: Plumas con Pluma.desde_funcion (decorador) ───────────────
    print("--- Demo 4: Herramienta personalizada con @Pluma.desde_funcion ---\n")

    from pluma.pluma import Pluma

    @Pluma.desde_funcion
    def fibonacci(n: int) -> str:
        """Calcula los primeros N números de la secuencia de Fibonacci."""
        if n <= 0:
            return "[]"
        seq: list[int] = []
        a, b = 0, 1
        for _ in range(n):
            seq.append(a)
            a, b = b, a + b
        return str(seq)

    agente.reiniciar().emplumar(fibonacci)

    resultado = await agente.volar(
        "Calcula los primeros 10 números de Fibonacci y dime cuál es el mayor."
    )
    print(f"Resultado: {resultado.mensaje_final}")
    print(f"Estado: {resultado.estado.value} | Tokens: {resultado.tokens_usados}")


if __name__ == "__main__":
    asyncio.run(main())
