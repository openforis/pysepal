"""All modules used to create an Planet interface.

Package to access all the widget, model and tiles to create an Planet interface in pysepal.

Every module content can be called directly from the package.

Example:
    .. jupyter-execute::

        from pysepal import planetapi

        planetapi.PlanetModel()
"""

from pysepal._removed import removed_name_error

from .planet_model import *

# Widgets removed in 5.0 with sepalwidgets, and what replaces them.
_REMOVED = {
    "PlanetView": "pysepal.planetapi.PlanetModel with your own Solara form",
    "InfoView": "pysepal.planetapi.PlanetModel with your own Solara form",
    "InfoCard": "pysepal.planetapi.PlanetModel with your own Solara form",
}


def __getattr__(name: str):
    if name in _REMOVED:
        raise removed_name_error(__name__, name, _REMOVED[name])
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
