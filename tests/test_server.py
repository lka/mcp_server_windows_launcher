"""Tests für die Windows-Launcher-Funktionen."""

import os
import pytest
from unittest.mock import patch

from mcp_server_windows_launcher.server import (
    find_edge_executable,
    ensure_absolute_path,
    open_in_edge,
    open_with_default_app,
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
