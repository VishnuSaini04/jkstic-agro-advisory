"""Compatibility entry point for existing uvicorn backend.main:app commands."""

from main import app

__all__ = ["app"]
