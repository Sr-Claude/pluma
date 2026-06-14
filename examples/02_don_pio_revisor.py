"""
Ejemplo 02: Don Pío revisa código — agente con herramientas de archivos.

Muestra:
- crear_don_pio(): agente revisor predefinido
- volar(): ciclo ReAct con uso de herramientas (leer_archivo)
- Inspección de ResultadoVuelo: pasos, tokens, duración
- Cómo usar Pluma.crear() para añadir herramientas propias

Ejecuta con:
    python examples/02_don_pio_revisor.py
"""

import asyncio
from pathlib import Path

from pluma.pluma import Pluma
from pluma.predefinidos import crear_don_pio
from pluma.proveedores.ollama import ProveedorOllama

# Código de ejemplo que Don Pío va a revisar (creado en tiempo de ejecución)
CODIGO_A_REVISAR = '''
def calcular_promedio(numeros):
    total = 0
    for n in numeros:
        total = total + n
    promedio = total / len(numeros)
    return promedio

def buscar_usuario(id, db):
    query = f"SELECT * FROM users WHERE id = {id}"
    return db.execute(query)

class Contador:
    def __init__(self):
        self.count = 0

    def incrementar(self):
        self.count = self.count + 1
        return self.count

    def resetear(self):
        self.count == 0  # bug: debería ser =
'''


async def main() -> None:
    # Guardar el código de ejemplo en un archivo temporal
    archivo_temp = Path("codigo_ejemplo.py")
    archivo_temp.write_text(CODIGO_A_REVISAR, encoding="utf-8")

    # Añadir pluma personalizada: contar líneas
    def _contar_lineas(ruta: str) -> str:
        """Cuenta el número de líneas de un archivo."""
        lineas = Path(ruta).read_text(encoding="utf-8").splitlines()
        return f"{len(lineas)} líneas en '{ruta}'"

    pluma_contar = Pluma.crear(
        nombre="contar_lineas",
        descripcion="Cuenta el número de líneas de un archivo de código.",
        funcion=_contar_lineas,
    )

    # Crear Don Pío con su pluma extra
    don_pio = crear_don_pio(ProveedorOllama(modelo="llama3.2"))
    don_pio.emplumar(pluma_contar)

    print("=" * 60)
    print(f"  {don_pio}")
    print(f"  Herramientas: {don_pio.plumas_disponibles}")
    print("=" * 60)

    # ── Lanzar revisión ───────────────────────────────────────────────────
    print(f"\nRevisando {archivo_temp}...\n")

    resultado = await don_pio.volar(
        f"Revisa el archivo '{archivo_temp}' en busca de bugs, "
        "vulnerabilidades y malas prácticas. Sé específico y directo."
    )

    # ── Mostrar resultado ─────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  REVISIÓN DE DON PÍO")
    print("=" * 60)
    print(resultado.mensaje_final)

    # ── Estadísticas del vuelo ────────────────────────────────────────────
    print("\n" + "-" * 60)
    print(f"  Pasos ejecutados: {len(resultado.pasos)}")
    print(f"  Tokens usados:    {resultado.tokens_usados}")
    print(f"  Duración:         {resultado.duracion_segundos:.2f}s")
    print(f"  Estado:           {resultado.estado.value}")

    for i, paso in enumerate(resultado.pasos, 1):
        if paso.accion:
            print(f"  Paso {i}: {paso.accion}({list(paso.argumentos.keys())})")

    # ── Limpiar archivo temporal ──────────────────────────────────────────
    archivo_temp.unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
