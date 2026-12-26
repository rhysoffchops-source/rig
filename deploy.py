"""Unified Modal deployment entrypoint for the RIG API and Studio services."""

from rig.app import app
import rig.api as _api
import studio as _studio

__all__ = ["app"]
