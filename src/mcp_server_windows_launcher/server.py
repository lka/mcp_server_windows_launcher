#!/usr/bin/env python3
"""MCP Server für Windows-Programmsteuerung.

Ein MCP-Server-Plugin, das Windows-spezifische Funktionen bereitstellt:
    - Öffnen von Dateien im Microsoft Edge Browser
    - Öffnen von Dateien mit der Standard-Anwendung

Copyright:
    2025
License:
    MIT
"""

import subprocess
import os
from typing import Any
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent


# Konstanten für Edge-Browser-Pfade
EDGE_PATHS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_edge_executable() -> str | None:
    """Suche nach der Edge-Executable in typischen Installationspfaden.

    Returns:
        str | None: Pfad zur Edge-Executable oder None wenn nicht gefunden
    """
    for path in EDGE_PATHS:
        if os.path.exists(path):
            return path
    return None


def ensure_absolute_path(file_path: str) -> str:
    """Konvertiere relativen Pfad zu absolutem Pfad falls nötig.

    Args:
        file_path (str): Der zu prüfende Dateipfad

    Returns:
        str: Absoluter Pfad zur Datei
    """
    if os.path.isabs(file_path):
        return file_path

    # Wenn IMAGE_SELECTOR_WORKING_DIR gesetzt ist, verwende diesen als Basis
    base_dir = os.environ.get("IMAGE_SELECTOR_WORKING_DIR", os.getcwd())
    return os.path.join(base_dir, file_path)


async def open_in_edge(file_paths: list[str], new_window: bool = False) -> list[str]:
    """Öffne eine oder mehrere Dateien im Edge-Browser.

    Args:
        file_paths (list[str]): Liste der zu öffnenden Dateipfade
        new_window (bool, optional): Ob jede Datei in neuem Fenster geöffnet werden soll

    Returns:
        list[str]: Liste von Statusmeldungen für jede Datei
    """
    if not file_paths:
        return ["Fehler: Keine Dateipfade angegeben"]

    results = []
    edge_exe = find_edge_executable() or "msedge"  # Fallback auf PATH

    for file_path in file_paths:
        abs_path = ensure_absolute_path(file_path)

        if not os.path.exists(abs_path):
            results.append(f"❌ Datei nicht gefunden: {abs_path}")
            continue

        try:
            args = [edge_exe, abs_path]
            if new_window:
                args.insert(1, "--new-window")

            subprocess.Popen(args, shell=True)
            results.append(f"✅ Geöffnet: {abs_path}")
        except Exception as e:
            results.append(f"❌ Fehler beim Öffnen von {abs_path}: {str(e)}")

    return results


async def open_with_default_app(file_path: str) -> str:
    """Öffne eine Datei mit der Standard-Anwendung.

    Args:
        file_path (str): Pfad zur zu öffnenden Datei

    Returns:
        str: Statusmeldung über Erfolg oder Fehler
    """
    if not file_path:
        return "Fehler: Kein Dateipfad angegeben"

    abs_path = ensure_absolute_path(file_path)

    if not os.path.exists(abs_path):
        return f"❌ Datei nicht gefunden: {abs_path}"

    try:
        os.startfile(abs_path)
        return f"✅ Geöffnet mit Standard-App: {abs_path}"
    except Exception as e:
        return f"❌ Fehler: {str(e)}"


# Server-Instanz erstellen (Name identifiziert den Server im MCP-System)
app = Server("windows-launcher")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """Liste der verfügbaren Windows-Tools.

    Diese Funktion registriert die Tools, die dieser Server bereitstellt:
        - open_in_edge: Dateien im Edge-Browser öffnen
        - open_with_default_app: Dateien mit Standard-Anwendungen öffnen

    Returns:
        list[Tool]: Liste der verfügbaren Tools mit Schemas
    """
    return [
        Tool(
            name="open_in_edge",
            description="Öffnet eine oder mehrere Dateien im Microsoft Edge Browser",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_paths": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Liste der zu öffnenden Dateipfade (absolut)",
                    },
                    "new_window": {
                        "type": "boolean",
                        "description": "Ob jede Datei in einem neuen Fenster geöffnet werden soll",
                        "default": False,
                    },
                },
                "required": ["file_paths"],
            },
        ),
        Tool(
            name="open_with_default_app",
            description="Öffnet eine Datei mit der Standard-Anwendung",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Pfad zur Datei (absolute Windows-Pfade)",
                    },
                },
                "required": ["file_path"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Verarbeite Tool-Aufrufe und führe die entsprechende Aktion aus.

    Args:
        name (str): Name des aufzurufenden Tools
        arguments (Any): Argumente für das Tool als Dictionary

    Returns:
        list[TextContent]: Liste von Textausgaben mit Statusinformationen
    """
    if name == "open_in_edge":
        results = await open_in_edge(
            file_paths=arguments.get("file_paths", []),
            new_window=arguments.get("new_window", False),
        )
        return [TextContent(type="text", text="\n".join(results))]

    elif name == "open_with_default_app":
        result = await open_with_default_app(arguments.get("file_path", ""))
        return [TextContent(type="text", text=result)]

    return [TextContent(type="text", text=f"Unbekanntes Tool: {name}")]


async def main() -> None:
    """Starte den MCP-Server mit stdio-Kommunikation.

    Diese Funktion initialisiert den Server und wartet auf Anfragen über
    stdio-Streams. Der Server läuft bis zum Programm-Ende oder bis die
    Streams geschlossen werden.
    """
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())


def run_server():
    """Entry point for the server executable.

    This function serves as the main entry point when the server is run as a command-line
    application. It properly handles the async main function using asyncio.
    """
    import asyncio

    asyncio.run(main())
