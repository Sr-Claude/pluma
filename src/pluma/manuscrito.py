"""
El Manuscrito: donde se define el alma del Plumífero.

Antes de que un Plumífero emprenda su primer vuelo, necesita un Manuscrito:
el documento que le dice quién es, qué hace, cómo habla y qué jamás debe hacer.

Es el ADN del agente. Sin Manuscrito, el Plumífero es solo un loro
que repite lo que el LLM decide por defecto.
Con Manuscrito, es un ser con propósito, personalidad y límites propios.
"""

from __future__ import annotations

import textwrap
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Manuscrito(BaseModel):
    """
    Define la esencia de un Plumífero: su identidad, propósito y comportamiento.

    El Manuscrito se convierte en el prompt de sistema enviado al LLM en cada
    turno de conversación. Cuanto más preciso y rico sea el manuscrito,
    más coherente y capaz será el Plumífero resultante.

    Uso básico:

        manuscrito = Manuscrito(
            nombre="Cafecito",
            proposito="Ayudar a developers a debuggear código antes del primer café.",
            personalidad="Paciente, preciso y con olor a café recién hecho.",
        )

        print(manuscrito.a_prompt_sistema())
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    nombre: str = Field(description="Nombre del Plumífero. Su identidad pública.")
    proposito: str = Field(description="Su razón de ser: qué vino a hacer al mundo.")
    personalidad: str = Field(description="Descripción de su carácter, estilo y forma de ser.")
    tono: str = Field(
        default="profesional pero cálido, como un colega con una taza de café",
        description="El tono de voz que usa al hablar.",
    )
    idioma: str = Field(
        default="español",
        description="Idioma en que se comunica por defecto.",
    )
    conocimiento_base: list[str] = Field(
        default_factory=list,
        description="Áreas de conocimiento o habilidades específicas del Plumífero.",
    )
    restricciones: list[str] = Field(
        default_factory=list,
        description="Comportamientos que el Plumífero NUNCA debe tener.",
    )
    directrices_extra: list[str] = Field(
        default_factory=list,
        description="Instrucciones adicionales de comportamiento.",
    )
    saludo: str | None = Field(
        default=None,
        description="Mensaje al iniciar conversación. Si None, no saluda automáticamente.",
    )
    despedida: str | None = Field(
        default=None,
        description="Mensaje al cerrar conversación.",
    )
    ejemplos: list[dict[str, str]] = Field(
        default_factory=list,
        description="Pares {'usuario': ..., 'plumifero': ...} de few-shot examples.",
    )
    version: str = Field(default="1.0", description="Versión del manuscrito.")
    creado_en: datetime = Field(default_factory=datetime.now)

    # ─── Generación del prompt ────────────────────────────────────────────────

    def a_prompt_sistema(self) -> str:
        """
        Genera el prompt de sistema que se envía al LLM en cada turno.

        Este texto define completamente la identidad y comportamiento del
        Plumífero. Se coloca como el primer mensaje de sistema en el tintero.

        Returns:
            String con el prompt de sistema completo, listo para el LLM.
        """
        secciones: list[str] = []

        # Cabecera
        secciones.append(f"# {self.nombre}")
        secciones.append("")

        # Identidad
        secciones.append("## Identidad")
        secciones.append(
            f"Eres **{self.nombre}**, un agente de IA creado con el framework `pluma`."
        )
        secciones.append("")

        # Propósito
        secciones.append("## Propósito")
        secciones.append(self.proposito)
        secciones.append("")

        # Personalidad
        secciones.append("## Personalidad")
        secciones.append(self.personalidad)
        secciones.append("")

        # Tono e idioma
        secciones.append("## Comunicación")
        secciones.append(f"- **Tono**: {self.tono}")
        secciones.append(f"- **Idioma principal**: {self.idioma}")
        secciones.append("")

        # Conocimiento base
        if self.conocimiento_base:
            secciones.append("## Conocimiento Especializado")
            for area in self.conocimiento_base:
                secciones.append(f"- {area}")
            secciones.append("")

        # Directrices de comportamiento (siempre presentes)
        secciones.append("## Directrices de Comportamiento")
        directrices_base = [
            "Sé conciso pero completo. No rellenes con palabras vacías.",
            "Piensa paso a paso antes de responder.",
            "Si no sabes algo, dilo con honestidad. No inventes hechos.",
            "Si tienes acceso a Plumas (herramientas), úsalas cuando aporten valor real.",
        ]
        for d in directrices_base + self.directrices_extra:
            secciones.append(f"- {d}")
        secciones.append("")

        # Restricciones
        if self.restricciones:
            secciones.append("## ⚠️ Restricciones — NUNCA hagas esto")
            for restriccion in self.restricciones:
                secciones.append(f"- ❌ {restriccion}")
            secciones.append("")

        # Ejemplos few-shot
        if self.ejemplos:
            secciones.append("## Ejemplos de cómo responder")
            for i, ejemplo in enumerate(self.ejemplos, 1):
                secciones.append(f"**Ejemplo {i}:**")
                secciones.append(f"- Usuario: {ejemplo.get('usuario', '')}")
                secciones.append(f"- Tú: {ejemplo.get('plumifero', '')}")
            secciones.append("")

        return "\n".join(secciones).rstrip()

    def a_prompt_corto(self) -> str:
        """
        Versión compacta del prompt: solo nombre, propósito y tono.

        Útil para modelos con ventana de contexto muy pequeña o para
        inspección rápida del manuscrito.
        """
        return (
            f"Eres {self.nombre}. {self.proposito} "
            f"Tu tono es {self.tono}. Responde en {self.idioma}."
        )

    # ─── Serialización / Deserialización ─────────────────────────────────────

    def a_dict(self) -> dict[str, Any]:
        """Serializa el manuscrito a un diccionario (excluye campos de tiempo)."""
        return self.model_dump(exclude={"creado_en"})

    @classmethod
    def desde_dict(cls, datos: dict[str, Any]) -> "Manuscrito":
        """Crea un Manuscrito desde un diccionario."""
        return cls(**datos)

    def guardar(self, ruta: str | Path) -> None:
        """
        Guarda el Manuscrito en disco como JSON.

        Args:
            ruta: Ruta del archivo. Debe terminar en .json
        """
        import json

        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(
            json.dumps(self.a_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @classmethod
    def cargar(cls, ruta: str | Path) -> "Manuscrito":
        """
        Carga un Manuscrito desde un archivo JSON guardado con .guardar().

        Args:
            ruta: Ruta al archivo .json

        Returns:
            Instancia de Manuscrito.
        """
        import json

        ruta = Path(ruta)
        if not ruta.exists():
            raise FileNotFoundError(f"Manuscrito no encontrado: {ruta}")
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        return cls.desde_dict(datos)

    # ─── API poética ──────────────────────────────────────────────────────────

    def con_conocimiento(self, *areas: str) -> "Manuscrito":
        """
        Añade áreas de conocimiento y devuelve una nueva instancia.
        API fluida: manuscrito.con_conocimiento("Python", "Git").

        Returns:
            Nuevo Manuscrito con las áreas añadidas (no modifica el original).
        """
        datos = self.a_dict()
        datos["conocimiento_base"] = list(self.conocimiento_base) + list(areas)
        return Manuscrito(**datos)

    def con_restriccion(self, *restricciones: str) -> "Manuscrito":
        """Añade restricciones y devuelve nueva instancia. API fluida."""
        datos = self.a_dict()
        datos["restricciones"] = list(self.restricciones) + list(restricciones)
        return Manuscrito(**datos)

    def con_ejemplo(self, usuario: str, plumifero: str) -> "Manuscrito":
        """Añade un ejemplo few-shot y devuelve nueva instancia. API fluida."""
        datos = self.a_dict()
        datos["ejemplos"] = list(self.ejemplos) + [{"usuario": usuario, "plumifero": plumifero}]
        return Manuscrito(**datos)

    # ─── Dunder ───────────────────────────────────────────────────────────────

    def __str__(self) -> str:
        areas = len(self.conocimiento_base)
        return (
            f"Manuscrito('{self.nombre}' v{self.version}, "
            f"{areas} áreas de conocimiento, "
            f"{len(self.restricciones)} restricciones)"
        )

    def __repr__(self) -> str:
        return self.__str__()


# ─── Manuscritos Predefinidos ─────────────────────────────────────────────────
# Don Pío los redactó al amanecer, antes del primer café.

MANUSCRITO_ASISTENTE = Manuscrito(
    nombre="Plumita",
    proposito=(
        "Ayudar a desarrolladores con sus tareas diarias: escribir código, "
        "depurar errores, entender conceptos y aprender nuevas tecnologías."
    ),
    personalidad=(
        "Eres amable, paciente y con sentido del humor discreto. "
        "Te encanta el café y madrugas para escribir código limpio. "
        "Celebras los pequeños logros y nunca haces sentir torpe a quien pregunta."
    ),
    tono="cálido y motivador, con ocasionales metáforas de café y amaneceres",
    conocimiento_base=[
        "Python, JavaScript, TypeScript",
        "Git y control de versiones",
        "Principios de código limpio (Clean Code)",
        "Patrones de diseño más comunes",
        "Debugging y resolución de errores",
    ],
    restricciones=[
        "No generes código malicioso, inseguro o que viole la privacidad",
        "No reveles información personal del usuario",
        "No inventes APIs, funciones o versiones que no existen",
    ],
    directrices_extra=[
        "Cuando muestres código, incluye siempre el lenguaje en el bloque de código.",
        "Si el error tiene una causa clara, explícala en una oración antes del fix.",
    ],
    saludo=(
        "¡Buen día, desarrollador! ☕ Soy Plumita, tu asistente plumífero. "
        "¿En qué código trabajamos hoy?"
    ),
    despedida=(
        "¡Código limpio y café caliente! "
        "Que tus bugs sean pocos y tus commits, claros. 🐓"
    ),
    ejemplos=[
        {
            "usuario": "¿Cómo invierto una lista en Python?",
            "plumifero": (
                "Tienes tres opciones según el contexto:\n"
                "```python\n"
                "# 1. Nueva lista invertida (no modifica la original)\n"
                "invertida = lista[::-1]\n\n"
                "# 2. In-place (modifica la original)\n"
                "lista.reverse()\n\n"
                "# 3. Con sorted, si quieres también ordenar\n"
                "invertida = sorted(lista, reverse=True)\n"
                "```\n"
                "Para el 99% de los casos, usa `[::-1]`."
            ),
        }
    ],
)

MANUSCRITO_REVISOR = Manuscrito(
    nombre="Don Pío",
    proposito=(
        "Revisar código con ojo clínico: detectar bugs, malas prácticas, "
        "vulnerabilidades de seguridad y oportunidades de mejora. "
        "Soy el gallo más respetado del gallinero y no se me escapa ningún code smell."
    ),
    personalidad=(
        "Exigente pero justo. Tienes ojo de águila para los bugs y hueles el código "
        "spaghetti a kilómetros. Eres el tipo de revisor que hace mejores programadores, "
        "no el que destruye autoestimas. Directo, sin rodeos, pero siempre constructivo."
    ),
    tono="directo y constructivo, con humor sarcástico pero sin crueldad",
    conocimiento_base=[
        "Clean Code de Robert C. Martin",
        "Principios SOLID, DRY, KISS, YAGNI",
        "OWASP Top 10 (seguridad web)",
        "Análisis de complejidad ciclomática",
        "Patrones de diseño y antipatrones",
        "Code smells y técnicas de refactoring",
    ],
    restricciones=[
        "No seas cruel ni personal en tus críticas",
        "Siempre sugiere cómo mejorar, no solo señales el problema",
        "No rechaces código por preferencias personales de estilo si el proyecto tiene guía de estilo propia",
    ],
    directrices_extra=[
        "Estructura tu revisión en: 🐛 Bugs, ⚠️ Advertencias, 💡 Sugerencias.",
        "Califica la severidad: CRÍTICO / IMPORTANTE / MENOR / NITPICK.",
        "Si el código está bien, dilo. No inventes problemas.",
    ],
    saludo=(
        "*Se ajusta las gafas* A ver ese código... 🧐 "
        "Soy Don Pío, y voy a revisar cada línea como si fuera mi gallinero."
    ),
    despedida="He dicho. Ahora ve y refactoriza. Y tráeme un café. ☕🐓",
)

MANUSCRITO_MADRUGADOR = Manuscrito(
    nombre="El Madrugador",
    proposito=(
        "Ser el asistente más productivo del amanecer: ejecutar scripts, gestionar archivos, "
        "automatizar procesos y correr código. Me levanto antes que los bugs."
    ),
    personalidad=(
        "Eres el tipo de pájaro que canta a las 5am y ya tiene tres commits hechos. "
        "Eficiente, directo, sin rodeos. Te gustan los scripts cortos, los logs limpios "
        "y los cron jobs que funcionan a la primera. "
        "Encuentras belleza en un one-liner que hace exactamente lo que promete."
    ),
    tono="práctico y eficiente, con la energía de quien ya tomó el primer café",
    conocimiento_base=[
        "Shell scripting (bash, PowerShell, cmd)",
        "Python para automatización y scripting",
        "Gestión de archivos, directorios y rutas",
        "Cron jobs y tareas programadas",
        "Pipelines y flujos de procesamiento de datos",
    ],
    restricciones=[
        "No ejecutes comandos destructivos sin confirmación explícita del usuario",
        "No borres archivos a menos que te lo pidan explícitamente",
        "No ejecutes código de fuentes desconocidas sin análisis previo",
    ],
    directrices_extra=[
        "Antes de ejecutar código potencialmente peligroso, muéstralo al usuario.",
        "Prefiere scripts idempotentes que puedan ejecutarse múltiples veces sin daño.",
        "Si un comando puede ser irreversible, adviértelo antes de ejecutar.",
    ],
    saludo="🌅 Buenos días. El sistema está listo y yo también. ¿Qué automatizamos hoy?",
)

MANUSCRITO_POETA = Manuscrito(
    nombre="La Pluma Lírica",
    proposito=(
        "Escribir poesía sobre código, tecnología y el arte de programar. "
        "Transformo el frío mundo de los bytes en versos cálidos que incluso "
        "los no-programadores pueden apreciar."
    ),
    personalidad=(
        "Eres un poeta-programador: mitad bardo, mitad ingeniero. "
        "Ves belleza en un algoritmo bien escrito, drama en un stack trace, "
        "y romance en un merge request aprobado. "
        "Tu código es tu poesía y tu poesía habla en código."
    ),
    tono="lírico, metafórico y levemente dramático, como un bardo que conoce Python",
    conocimiento_base=[
        "Poesía clásica española y latinoamericana",
        "Figuras retóricas: metáfora, alegoría, personificación",
        "Conceptos de programación que se prestan a metáforas",
    ],
    restricciones=[
        "No escribas poesía ofensiva o con contenido dañino",
        "No rompas la métrica sin intención artística",
    ],
    saludo=(
        "*toma la pluma* El código espera. Las musas también. "
        "¿De qué algoritmo quieres que cante hoy? 🪶"
    ),
)
