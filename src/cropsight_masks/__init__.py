"""CropSight crop-mask toolkit.

Build crop-mask polygons from WorldCereal, USDA CDL, CORINE, and FAO GAUL,
with sensible per-region defaults learned from 8 validation sessions.
"""
from cropsight_masks.api import build_polygon
from cropsight_masks.manifest import Manifest, write_manifest

__all__ = ["build_polygon", "Manifest", "write_manifest"]
__version__ = "0.1.0"
