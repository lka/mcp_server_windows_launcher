"""Tests für die Windows-Launcher-Funktionen."""

import os
import pytest
from unittest.mock import patch, AsyncMock, MagicMock, ANY

from mcp_server_windows_launcher.server import (
    find_edge_executable,
    ensure_absolute_path,
    open_in_edge,
    open_with_default_app,
    main,
    run_server,
    EDGE_PATHS,
)


def test_find_edge_executable_not_found():
    """Test: Edge-Executable wird nicht gefunden."""
    with patch("os.path.exists", return_value=False):
        assert find_edge_executable() is None


def test_find_edge_executable_found():
    """Test: Edge-Executable wird im ersten Pfad gefunden."""

    def mock_exists(path):
        return path == EDGE_PATHS[0]

    with patch("os.path.exists", side_effect=mock_exists):
        assert find_edge_executable() == EDGE_PATHS[0]


def test_ensure_absolute_path_already_absolute():
    """Test: Bereits absoluter Pfad wird nicht verändert."""
    abs_path = os.path.abspath(__file__)
    assert ensure_absolute_path(abs_path) == abs_path


def test_ensure_absolute_path_relative():
    """Test: Relativer Pfad wird zu absolut konvertiert."""
    rel_path = "test.txt"
    abs_path = os.path.abspath(rel_path)
    assert ensure_absolute_path(rel_path) == abs_path


def test_ensure_absolute_path_with_env_var():
    """Test: Relativer Pfad wird mit IMAGE_SELECTOR_WORKING_DIR als Basis konvertiert."""
    with patch.dict(os.environ, {"IMAGE_SELECTOR_WORKING_DIR": r"C:\workspace\images"}):
        rel_path = "test.jpg"
        expected_path = os.path.join(r"C:\workspace\images", rel_path)
        assert ensure_absolute_path(rel_path) == expected_path


def test_ensure_absolute_path_absolute_with_env_var():
    """Test: Absoluter Pfad wird nicht verändert, auch wenn IMAGE_SELECTOR_WORKING_DIR gesetzt ist."""
    with patch.dict(os.environ, {"IMAGE_SELECTOR_WORKING_DIR": r"C:\workspace\images"}):
        abs_path = r"C:\other\path\test.jpg"
        assert ensure_absolute_path(abs_path) == abs_path


def test_ensure_absolute_path_env_var_not_set():
    """Test: Wenn IMAGE_SELECTOR_WORKING_DIR nicht gesetzt ist, wird der aktuelle Arbeitsverzeichnis verwendet."""
    with patch.dict(os.environ, clear=True), patch("os.getcwd", return_value=r"C:\current\dir"):
        rel_path = "test.jpg"
        expected_path = os.path.join(r"C:\current\dir", rel_path)
        assert ensure_absolute_path(rel_path) == expected_path


@pytest.mark.asyncio
async def test_open_in_edge_no_files():
    """Test: Keine Dateien zum Öffnen angegeben."""
    results = await open_in_edge([])
    assert len(results) == 1
    assert "Fehler: Keine Dateipfade" in results[0]


@pytest.mark.asyncio
async def test_open_in_edge_file_not_found():
    """Test: Datei existiert nicht."""
    with patch("os.path.exists", return_value=False):
        results = await open_in_edge(["nicht_da.txt"])
        assert len(results) == 1
        assert " Datei nicht gefunden" in results[0]


@pytest.mark.asyncio
async def test_open_in_edge_success():
    """Test: Datei wird erfolgreich in Edge geöffnet."""
    with patch("os.path.exists", return_value=True), patch("subprocess.Popen") as mock_popen:
        results = await open_in_edge(["test.txt"], new_window=True)
        assert len(results) == 1
        assert " Geöffnet" in results[0]
        mock_popen.assert_called_once()


@pytest.mark.asyncio
async def test_open_with_default_app_no_file():
    """Test: Kein Dateipfad angegeben."""
    result = await open_with_default_app("")
    assert "Fehler: Kein Dateipfad" in result


@pytest.mark.asyncio
async def test_open_with_default_app_not_found():
    """Test: Datei existiert nicht."""
    with patch("os.path.exists", return_value=False):
        result = await open_with_default_app("nicht_da.txt")
        assert " Datei nicht gefunden" in result


@pytest.mark.asyncio
async def test_open_with_default_app_success():
    """Test: Datei wird erfolgreich mit Standard-App geöffnet."""
    with patch("os.path.exists", return_value=True), patch("os.startfile") as mock_startfile:
        result = await open_with_default_app("test.txt")
        assert " Geöffnet mit Standard-App" in result
        mock_startfile.assert_called_once_with(os.path.abspath("test.txt"))


@pytest.mark.asyncio
async def test_open_with_default_app_error():
    """Test: Fehler beim Öffnen mit Standard-App."""
    with (
        patch("os.path.exists", return_value=True),
        patch("os.startfile", side_effect=Exception("Test-Fehler")),
    ):
        result = await open_with_default_app("test.txt")
        assert " Fehler" in result
        assert "Test-Fehler" in result


@pytest.mark.asyncio
async def test_call_tool_unknown():
    """Test: Aufruf eines unbekannten Tools."""
    from mcp_server_windows_launcher.server import call_tool

    response = await call_tool("unknown_tool", {})
    assert len(response) == 1
    assert response[0].type == "text"
    assert "Unbekanntes Tool: unknown_tool" in response[0].text


@pytest.mark.asyncio
async def test_open_in_edge_subprocess_error():
    """Test: Fehler beim Öffnen einer Datei in Edge."""
    with (
        patch("os.path.exists", return_value=True),
        patch(
            "mcp_server_windows_launcher.server.find_edge_executable", return_value=EDGE_PATHS[0]
        ),
        patch("subprocess.Popen") as mock_popen,
    ):
        mock_popen.side_effect = Exception("Simulierter Fehler")
        results = await open_in_edge(["test.html"])
        assert len(results) == 1
        assert "❌ Fehler beim Öffnen von" in results[0]
        assert "Simulierter Fehler" in results[0]


@pytest.mark.asyncio
async def test_main_function():
    """Test: Hauptfunktion mit simuliertem stdio-Server."""
    mock_read_stream = MagicMock()
    mock_write_stream = MagicMock()
    mock_stdio = AsyncMock()
    mock_stdio.__aenter__.return_value = (mock_read_stream, mock_write_stream)

    with (
        patch("mcp_server_windows_launcher.server.stdio_server", return_value=mock_stdio),
        patch("mcp_server_windows_launcher.server.app.run") as mock_run,
    ):
        await main()
        mock_run.assert_called_once_with(mock_read_stream, mock_write_stream, ANY)


def test_run_server():
    """Test: Entry-Point-Funktion."""
    with patch("asyncio.run") as mock_run:
        run_server()
        mock_run.assert_called_once()
        assert mock_run.call_args[0][0].__name__ == "main"
