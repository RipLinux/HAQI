"""Compatibility exports for the canonical settings module."""

from app.core.config import Settings, get_settings

settings = get_settings()

__all__ = ["Settings", "get_settings", "settings"]
