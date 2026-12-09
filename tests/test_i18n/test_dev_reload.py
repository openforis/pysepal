"""A Solara dev server reloads the app when one of its message files changes."""

import sys
from pathlib import Path

import pytest

from pysepal.i18n import catalog
from pysepal.i18n.errors import CatalogError

LAYOUT = {
    "en": {"app": {"app": {"title": "Spatial Risk"}}},
    "fr": {"app": {"app": {"title": "Risque spatial"}}},
}


def _json_files(folder):
    return sorted(str(path.resolve()) for path in folder.glob("*/*.json"))


@pytest.fixture
def watched(monkeypatch):
    """Stand in for the dev server's file watcher and return what it was given."""
    reload = pytest.importorskip("solara.server.reload")
    files = []

    class Recorder:
        def add_file(self, file):
            files.append(file)

        def close(self):
            pass

    monkeypatch.setattr(reload.reloader, "watcher", Recorder())
    return files


def test_binding_hands_every_message_file_to_the_reloader(build_catalog, watched):
    folder = build_catalog(LAYOUT)
    catalog(folder)
    assert sorted(watched) == _json_files(folder)


def test_binding_again_watches_a_file_added_since(build_catalog, watched):
    folder = build_catalog(LAYOUT)
    catalog(folder)
    (folder / "es").mkdir()
    (folder / "es" / "app.json").write_text('{"app": {"title": "Riesgo espacial"}}')
    catalog(folder)
    assert sorted(set(watched)) == _json_files(folder)


def test_a_broken_catalogue_is_watched_so_its_fix_reloads(build_catalog, watched):
    folder = build_catalog({"en": {"a": {"hello": "Hi {name"}}})
    with pytest.raises(CatalogError):
        catalog(folder)
    assert watched == _json_files(folder)


def test_an_installed_catalogue_is_not_watched(build_catalog, watched, monkeypatch, tmp_path):
    # like Solara's own modules rule: nothing under the environment changes
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    catalog(build_catalog(LAYOUT))
    assert watched == []


def test_binding_outside_a_solara_server_loads_no_server_code(build_catalog, monkeypatch):
    # Voila and Jupyter kernels never import the reloader; binding must not either
    monkeypatch.delitem(sys.modules, "solara.server.reload", raising=False)
    catalog(build_catalog(LAYOUT))
    assert "solara.server.reload" not in sys.modules


def test_a_file_the_reloader_cannot_take_does_not_break_binding(build_catalog, monkeypatch):
    reload = pytest.importorskip("solara.server.reload")

    class Gone:
        def add_file(self, file):
            raise FileNotFoundError(file)

    monkeypatch.setattr(reload.reloader, "watcher", Gone())
    assert catalog(build_catalog(LAYOUT))._resolve("en", "app.title") == "Spatial Risk"


def test_paths_are_resolved_before_they_are_watched(build_catalog, watched, tmp_path):
    folder = build_catalog(LAYOUT)
    link = tmp_path / "linked"
    link.symlink_to(folder)
    catalog(link)
    assert sorted(watched) == _json_files(folder)
    assert all(Path(file).is_absolute() for file in watched)
