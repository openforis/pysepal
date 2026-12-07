"""Tests for the pysepal colours a Solara kernel sends to Vuetify."""

import solara

from pysepal.frontend.styles import dark_theme_colors, light_theme_colors
from pysepal.solara import setup_theme_colors


def test_every_pysepal_colour_reaches_the_browser(kernel_contexts):
    """Vuetify only learns the colours its ``ThemeColors`` widget syncs.

    Solara's per-kernel theme holds stock widgets with Vuetify's 8 colours, so
    ``menu`` or ``primary_contrast`` set on them never left Python.
    """
    with kernel_contexts():
        setup_theme_colors()
        themes = solara.lab.theme.themes
        sent = {"dark": themes.dark.get_state(), "light": themes.light.get_state()}

    # Voila's colours: the widgets pysepal installs when it is imported.
    for name, source in (("dark", dark_theme_colors), ("light", light_theme_colors)):
        colors = {k: v for k, v in source.get_state().items() if not k.startswith("_")}
        assert {key: sent[name].get(key) for key in colors} == colors


def test_a_rerender_reuses_the_colour_widgets(kernel_contexts):
    """Apps call ``setup_theme_colors`` in ``Page``, so once per render."""
    with kernel_contexts():
        setup_theme_colors()
        first = solara.lab.theme.themes.dark
        setup_theme_colors()
        assert solara.lab.theme.themes.dark is first


def test_the_stock_colour_widgets_are_closed(kernel_contexts):
    """Left open, a stock widget could repaint its colours over pysepal's."""
    with kernel_contexts():
        stock = solara.lab.theme.themes.dark
        setup_theme_colors()
        assert stock.comm is None
