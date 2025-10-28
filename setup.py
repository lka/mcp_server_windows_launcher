"""Setup script for backward compatibility with older pip versions."""

from setuptools import setup, find_packages

setup(
    name="mcp-server-windows-launcher",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
)
