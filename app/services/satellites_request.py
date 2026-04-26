"""
Compatibilidad de import para servicios satelitales.

Este archivo existe para mantener compatibilidad con rutas/imports que
referencian `satellites_request.py`. Reexporta la implementación real.
"""

from app.services.satellites_service import *  # noqa: F401,F403

