"""
🎨 console.py

Utilidades para imprimir mensajes y paneles estilizados en consola con Rich.
Centraliza la estética de logs operativos (inicialización de bases de datos,
seeds, confirmaciones y errores) en entornos locales y contenedores Docker.
"""

# ─────────────────
# 📦 Importaciones
# ─────────────────
# 🐍 Librería estándar
from collections.abc import Sequence
from typing import Any

# 🧩 Librerías de terceros
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

# 🏗️ Módulos internos de la aplicación
from app.core.config import settings
from app.utils.validators import is_list_of_tuples_with_n_elements

# 🎨 Colores solo en desarrollo: 'docker compose logs' los muestra bien.
#    En producción, texto plano: sin secuencias ANSI ([1;32m…) en los logs.
_is_dev = settings.ENV == "development"
console = Console(force_terminal=_is_dev, no_color=not _is_dev)


# ────────────────────────────────────────────────
# 🖼️ Funciones de salida en consola
# ────────────────────────────────────────────────
def print_panel(
    title: str,
    messages: Sequence[str | tuple[Any, ...]],
    border_style: str = "bold green",
    style: str | None = None,
) -> None:
    """
    Imprime un panel estilizado en consola con Rich.

    Args:
        title (str): Título del panel.
        messages (Sequence[str | tuple[Any, ...]]): Líneas o pares clave-valor.
        border_style (str): Estilo del borde y título del panel.
        style (str | None): Formato de presentación (ej. "check arrow").
    """
    if style == "check arrow" and is_list_of_tuples_with_n_elements(messages, 2):
        lines = [
            f"[bold green]✔[/bold green] [cyan]{key}[/cyan] → [bold]{value}[/bold]"
            for key, value in messages
        ]
    else:
        lines = [str(item) for item in messages]

    console.print()
    console.print(
        Panel.fit(
            "\n".join(lines),
            title=f"[{border_style}]{title}[/{border_style}]",
            border_style=border_style,
            title_align="center",
        )
    )


def print_success_message(message: str, success: bool = True) -> None:
    """Imprime una línea de estado de éxito o error en consola."""
    styled_text = (
        Text(f"✔ {message}", style="bold green")
        if success
        else Text(f"❌ {message}", style="bold red")
    )
    console.print(styled_text)