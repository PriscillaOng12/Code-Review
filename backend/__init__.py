"""Backend package for the AI Code Review Squad.

This file marks the backend directory as a Python package so that
relative imports work correctly when the application is executed as
a module. It exports the FastAPI app for convenience.
"""

from .main import app  # noqa: F401  re-export the FastAPI app