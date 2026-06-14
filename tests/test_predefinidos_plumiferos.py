"""
Tests de plumíferos predefinidos: fábricas crear_plumita, crear_don_pio,
crear_poeta y crear_madrugador.

Cubre:
- Devuelven instancias de Plumifero
- Tienen el Manuscrito correcto asignado
- Tienen al menos una Pluma incluida
- Aceptan kwargs de Plumifero (nombre, max_pasos)
- Cada llamada crea un Tintero nuevo (no comparten estado)
- Las plumas de cada agente no están duplicadas
"""

from __future__ import annotations

from unittest.mock import MagicMock

from pluma.manuscrito import (
    MANUSCRITO_ASISTENTE,
    MANUSCRITO_MADRUGADOR,
    MANUSCRITO_POETA,
    MANUSCRITO_REVISOR,
)
from pluma.plumifero import Plumifero
from pluma.predefinidos.plumiferos import (
    crear_don_pio,
    crear_madrugador,
    crear_plumita,
    crear_poeta,
)


def _proveedor() -> MagicMock:
    mock = MagicMock()
    mock.__class__.__name__ = "ProveedorMock"
    return mock


# ─── crear_plumita ────────────────────────────────────────────────────────────


def test_crear_plumita_devuelve_plumifero():
    assert isinstance(crear_plumita(_proveedor()), Plumifero)


def test_crear_plumita_usa_manuscrito_asistente():
    p = crear_plumita(_proveedor())
    assert p.manuscrito is MANUSCRITO_ASISTENTE


def test_crear_plumita_nombre():
    p = crear_plumita(_proveedor())
    assert p.nombre == MANUSCRITO_ASISTENTE.nombre


def test_crear_plumita_tiene_plumas():
    p = crear_plumita(_proveedor())
    assert len(p.plumas) > 0


def test_crear_plumita_acepta_nombre_override():
    p = crear_plumita(_proveedor(), nombre="Copito")
    assert p.nombre == "Copito"


def test_crear_plumita_acepta_max_pasos():
    p = crear_plumita(_proveedor(), max_pasos=3)
    assert p.max_pasos == 3


def test_crear_plumita_proveedor_asignado():
    proveedor = _proveedor()
    p = crear_plumita(proveedor)
    assert p.proveedor is proveedor


# ─── crear_don_pio ────────────────────────────────────────────────────────────


def test_crear_don_pio_devuelve_plumifero():
    assert isinstance(crear_don_pio(_proveedor()), Plumifero)


def test_crear_don_pio_usa_manuscrito_revisor():
    p = crear_don_pio(_proveedor())
    assert p.manuscrito is MANUSCRITO_REVISOR


def test_crear_don_pio_nombre():
    p = crear_don_pio(_proveedor())
    assert p.nombre == MANUSCRITO_REVISOR.nombre


def test_crear_don_pio_tiene_plumas():
    p = crear_don_pio(_proveedor())
    assert len(p.plumas) > 0


def test_crear_don_pio_puede_leer_archivos():
    p = crear_don_pio(_proveedor())
    assert "leer_archivo" in p.plumas_disponibles


def test_crear_don_pio_acepta_kwargs():
    p = crear_don_pio(_proveedor(), nombre="El Severo", max_pasos=7)
    assert p.nombre == "El Severo"
    assert p.max_pasos == 7


# ─── crear_poeta ─────────────────────────────────────────────────────────────


def test_crear_poeta_devuelve_plumifero():
    assert isinstance(crear_poeta(_proveedor()), Plumifero)


def test_crear_poeta_usa_manuscrito_poeta():
    p = crear_poeta(_proveedor())
    assert p.manuscrito is MANUSCRITO_POETA


def test_crear_poeta_nombre():
    p = crear_poeta(_proveedor())
    assert p.nombre == MANUSCRITO_POETA.nombre


def test_crear_poeta_tiene_plumas():
    p = crear_poeta(_proveedor())
    assert len(p.plumas) > 0


def test_crear_poeta_acepta_kwargs():
    p = crear_poeta(_proveedor(), nombre="Pablo Byteruda")
    assert p.nombre == "Pablo Byteruda"


# ─── crear_madrugador ────────────────────────────────────────────────────────


def test_crear_madrugador_devuelve_plumifero():
    assert isinstance(crear_madrugador(_proveedor()), Plumifero)


def test_crear_madrugador_usa_manuscrito_madrugador():
    p = crear_madrugador(_proveedor())
    assert p.manuscrito is MANUSCRITO_MADRUGADOR


def test_crear_madrugador_nombre():
    p = crear_madrugador(_proveedor())
    assert p.nombre == MANUSCRITO_MADRUGADOR.nombre


def test_crear_madrugador_tiene_muchas_plumas():
    p = crear_madrugador(_proveedor())
    assert len(p.plumas) >= 4


def test_crear_madrugador_puede_ejecutar_shell():
    p = crear_madrugador(_proveedor())
    assert "ejecutar_shell" in p.plumas_disponibles


def test_crear_madrugador_puede_ejecutar_python():
    p = crear_madrugador(_proveedor())
    assert "ejecutar_python" in p.plumas_disponibles


def test_crear_madrugador_puede_manejar_archivos():
    p = crear_madrugador(_proveedor())
    assert "leer_archivo" in p.plumas_disponibles
    assert "escribir_archivo" in p.plumas_disponibles


def test_crear_madrugador_acepta_kwargs():
    p = crear_madrugador(_proveedor(), max_pasos=20)
    assert p.max_pasos == 20


# ─── Propiedades comunes a todas las fábricas ─────────────────────────────────


def test_todas_las_fabricas_devuelven_plumifero():
    prov = _proveedor()
    for fabrica in [crear_plumita, crear_don_pio, crear_poeta, crear_madrugador]:
        assert isinstance(fabrica(prov), Plumifero)


def test_todas_las_fabricas_asignan_proveedor():
    prov = _proveedor()
    for fabrica in [crear_plumita, crear_don_pio, crear_poeta, crear_madrugador]:
        p = fabrica(prov)
        assert p.proveedor is prov


def test_todas_las_fabricas_tienen_manuscrito():
    prov = _proveedor()
    for fabrica in [crear_plumita, crear_don_pio, crear_poeta, crear_madrugador]:
        p = fabrica(prov)
        assert p.manuscrito is not None


def test_todas_las_fabricas_tienen_al_menos_una_pluma():
    prov = _proveedor()
    for fabrica in [crear_plumita, crear_don_pio, crear_poeta, crear_madrugador]:
        p = fabrica(prov)
        assert len(p.plumas) >= 1, f"{fabrica.__name__} no tiene plumas"


def test_cada_llamada_crea_tintero_independiente():
    prov = _proveedor()
    p1 = crear_plumita(prov)
    p2 = crear_plumita(prov)
    assert p1.tintero is not p2.tintero


def test_plumas_sin_duplicados_por_agente():
    prov = _proveedor()
    for fabrica in [crear_plumita, crear_don_pio, crear_poeta, crear_madrugador]:
        p = fabrica(prov)
        nombres = p.plumas_disponibles
        assert len(nombres) == len(set(nombres)), f"{fabrica.__name__} tiene plumas duplicadas"
