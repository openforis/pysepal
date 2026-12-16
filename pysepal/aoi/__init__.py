"""All modules used to create AOI selection interface.

Package to access all the widget, model and tiles to create an AOI selection interface available in pysepal.

Every module content can be called directly from the package.

Example:
    .. jupyter-execute::

        from pysepal import aoi

        aoi.AoiModel(gee=False)
"""

from pysepal._removed import removed_name_error

from .aoi_model import *

# Widgets removed in 5.0 with sepalwidgets, and what replaces them.
_REMOVED = {
    "AoiTile": "pysepal.solara.components.aoi.AoiView",
    "AoiView": "pysepal.solara.components.aoi.AoiView",
    "select_methods": "the methods argument of pysepal.solara.components.aoi.AoiView",
}


def __getattr__(name: str):
    if name in _REMOVED:
        raise removed_name_error(__name__, name, _REMOVED[name])
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
