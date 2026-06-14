"""
Ejemplo 01: Hola, Plumita — chat básico con el agente predefinido.

Muestra:
- Cómo instanciar Plumita con un proveedor
- dialogar(): conversación simple sin herramientas
- historia(): inspeccionar el historial completo
- reiniciar(): limpiar la memoria y empezar de nuevo

Ejecuta con:
    python examples/01_hola_plumita.py
"""

import asyncio

from pluma.predefinidos import crear_plumita
from pluma.proveedores.ollama import ProveedorOllama


async def main() -> None:
    # Instanciar Plumita con Ollama local
    plumita = crear_plumita(ProveedorOllama(modelo="llama3.2"))

    print("=" * 60)
    print(f"  {plumita}")
    print("=" * 60)

    # ── Conversación multi-turno ──────────────────────────────────────────
    print("\n--- Conversación ---\n")

    respuesta = await plumita.dialogar("¿Cuál es la diferencia entre list y tuple en Python?")
    print(f"Plumita: {respuesta}\n")

    # El contexto se conserva entre turnos
    respuesta = await plumita.dialogar("¿Y cuándo usar cada uno?")
    print(f"Plumita: {respuesta}\n")

    # ── Inspeccionar el historial ─────────────────────────────────────────
    historia = plumita.historia()
    print(f"--- Historial: {len(historia)} mensajes ---")
    for msg in historia:
        rol = msg["role"].upper()
        contenido_corto = msg["content"][:60].replace("\n", " ")
        print(f"  [{rol}] {contenido_corto}...")

    # ── Reiniciar y nueva sesión ──────────────────────────────────────────
    print("\n--- Reiniciando... ---\n")
    plumita.reiniciar()

    respuesta = await plumita.pensar("¿Qué es un decorador en Python?")
    print(f"Plumita (nueva sesión): {respuesta[:200]}...")
    print(f"\nMensajes en tintero ahora: {len(plumita.historia())}")


if __name__ == "__main__":
    asyncio.run(main())
