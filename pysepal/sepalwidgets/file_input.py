"""Custom FileInput widget that leverages vuetify templates and reads any :class:`FileSystem`.

Note: FileInputComponent has moved to pysepal.solara.components.inputs.file_input.
Importing it from this module is deprecated.
"""

from pathlib import Path, PurePosixPath
from typing import Optional, Tuple, Union

import ipyvuetify as v
from pysepal_api import SepalClient
from pysepal_api.errors import NotFound
from traitlets import Bool, Int, List, TraitError, Unicode, observe, validate
from traitlets import Union as UnionTrait

from pysepal.logger import log
from pysepal.message import msg
from pysepal.scripts.filesystem import (
    FileDetails,
    FileSystem,
    ListDirectoryResponse,
    LocalFileSystem,
    PathOutsideRootError,
    SandboxFileSystem,
)
from pysepal.sepalwidgets.widget import SepalWidget

__all__ = ["FileDetails", "FileInput", "ListDirectoryResponse"]


def local_files_allowed() -> bool:
    """Whether this process's own filesystem belongs to the person using the app."""
    from pysepal.solara.session_manager import serves_many_users

    return not serves_many_users()


def is_within(path: Union[str, Path], root: Union[str, Path]) -> bool:
    """Whether ``path`` stays inside ``root`` once ``..`` and symlinks are resolved."""
    try:
        return Path(path).resolve().is_relative_to(Path(root).resolve())
    except (OSError, RuntimeError, ValueError):
        return False


def _default_filesystem(root: str) -> Optional[FileSystem]:
    """The user's files when the caller names no filesystem, or None if there are none."""
    if local_files_allowed():
        # Rooted at home like the SEPAL workspace, so a relative path names the
        # same folder in both; only a root outside home bounds its own filesystem.
        home = LocalFileSystem()
        return home if not root or home.contains(root) else LocalFileSystem(root)

    from pysepal.solara.errors import SepalSessionError
    from pysepal.solara.utils import get_current_filesystem

    try:
        return get_current_filesystem()
    except SepalSessionError:
        return None


def _resolve_bounds(filesystem: FileSystem, root: str, initial_folder: str) -> Tuple[str, str]:
    """The absolute root and first folder of an input over ``filesystem``.

    Raises :class:`PathOutsideRootError` when ``root`` is not in the filesystem,
    e.g. a container path handed to a SEPAL workspace. A first folder outside the
    root falls back to the root.
    """
    resolved_root = filesystem.resolve(root or filesystem.root)
    try:
        initial = filesystem.resolve(initial_folder or resolved_root)
    except PathOutsideRootError:
        initial = None
    if initial is None or not initial.is_relative_to(resolved_root):
        log.warning(f"Initial folder {initial_folder} is outside {resolved_root}, using the root")
        initial = resolved_root
    return str(resolved_root), str(initial)


def _selection_trait():
    """A path in single mode, a list of paths in multiple mode."""
    return UnionTrait([Unicode(), List(Unicode())], default_value="").tag(sync=True)


class FileInput(v.VuetifyTemplate, SepalWidget):

    template_file = Unicode(str(Path(__file__).parent / "vue/FileInput.vue")).tag(sync=True)

    file_list = List([]).tag(sync=True)
    current_folder = Unicode("/").tag(sync=True)
    loading = Bool(False).tag(sync=True)
    extensions = List(Unicode()).tag(sync=True)
    label = Unicode("Select a file").tag(sync=True)
    value = _selection_trait()
    v_model = _selection_trait()
    file = _selection_trait()
    multiple = Bool(False).tag(sync=True)
    select_folders = Bool(False).tag(sync=True)
    clearable = Bool(True).tag(sync=True)
    error_messages = List([]).tag(sync=True)
    found_path = Unicode("").tag(sync=True)
    "A path pasted or typed in the browser, found for it to highlight."
    path_error = Unicode("").tag(sync=True)
    "Why the last path pasted or typed in the browser was not found."

    root = Unicode("/").tag(sync=True)

    reload_files = Int(0).tag(sync=True)
    base_path = Unicode("").tag(sync=True)

    filesystem: Optional[FileSystem] = None
    "Where the files live; None when this runtime gives the user no files."

    def __init__(
        self,
        initial_folder: str = "",
        root: str = "",
        sepal_client: SepalClient = None,
        filesystem: Optional[FileSystem] = None,
        multiple: bool = False,
        select_folders: bool = False,
        **kwargs,
    ):
        """Custom widget to select a file of the user, on the local disk or in SEPAL.

        Paths are absolute and ``value`` is one of them, or a list of them with
        ``multiple=True``. Read a selected file through :attr:`filesystem`, e.g.
        ``filesystem.local_copy(value)``.

        Args:
            initial_folder: The folder shown first, relative to the filesystem root
                unless absolute.
            root: The folder the user cannot leave, the filesystem root by default.
            sepal_client: Browse this client's SEPAL workspace.
            filesystem: Browse this filesystem. Takes precedence over ``sepal_client``.
                By default: the user's files for this runtime, see
                :func:`pysepal.solara.get_current_filesystem`.
            multiple: Select several files. ``value`` is then a ``list[str]``: a
                click adds or removes a file, and the selection is kept when the
                user enters another folder.
            select_folders: With ``multiple=True``, also select folders. A folder
                row still opens the folder: its check selects it.
        """
        self.client = sepal_client
        if filesystem is None and sepal_client is not None:
            filesystem = SandboxFileSystem(sepal_client)
        self.filesystem = filesystem if filesystem is not None else _default_filesystem(root)

        super().__init__(multiple=multiple, select_folders=select_folders, **kwargs)

        if self.filesystem is not None:
            try:
                bounds = _resolve_bounds(self.filesystem, root, initial_folder)
            except PathOutsideRootError as error:
                log.warning(f"FileInput shows no files: {error}")
                self.filesystem = None

        if self.filesystem is None:
            self.error_messages = [msg("widgets.fileinput.no_local_files")]
            self.file_list = []
            return

        self.root, self.initial_folder = bounds
        log.debug(f"FileInput root: {self.root}, initial folder: {self.initial_folder}")
        self.current_folder = self.initial_folder

        self.load_files()
        self.observe(self.load_files, "current_folder")
        self.observe(self.load_files, "reload_files")
        self.observe(lambda chg: setattr(self, "v_model", chg["new"]), "value")
        self.observe(lambda chg: setattr(self, "file", chg["new"]), "value")

    def _allows(self, path: str) -> bool:
        """Whether a path the browser sent may be listed or selected."""
        if self.filesystem is None:
            return False
        try:
            resolved = self.filesystem.resolve(path)
        except PathOutsideRootError:
            return False
        return resolved.is_relative_to(PurePosixPath(self.root))

    def vue_find_path(self, path: str) -> None:
        """Find a path pasted or typed in the browser: its folder opens, nothing is selected."""
        path = str(path).strip()
        try:
            entry = self._entry(path)
        except Exception as error:
            log.error(f"Failed to look for {path}: {error}")
            self.path_error = msg("widgets.fileinput.lookup_failed", path=path, error=error)
            return
        if entry is None:
            self.path_error = msg("widgets.fileinput.not_found", path=path)
            return

        self.path_error = ""
        folder = self.root if entry.path == self.root else str(PurePosixPath(entry.path).parent)
        if folder == self.current_folder:
            # no change to list it again, and the entry can be newer than the listing
            self.load_files()
        self.current_folder = folder
        self.found_path = entry.path

    def _entry(self, path: str) -> Optional[FileDetails]:
        """The folder, or the file this input takes, at a path inside the root.

        None when there is none; other failures to list its folder raise.
        """
        if not path or not self._allows(path):
            return None
        resolved = self.filesystem.resolve(path)
        if str(resolved) == self.root:
            return FileDetails(name=resolved.name, path=self.root, type="directory", size=0)
        try:
            listing = self.filesystem.list(str(resolved.parent), extensions=self.extensions)
        except (FileNotFoundError, NotADirectoryError, NotFound):
            return None
        return next((entry for entry in listing.files if entry.name == resolved.name), None)

    @validate("current_folder")
    def _keep_folder_in_root(self, proposal):
        if self._allows(proposal["value"]):
            return proposal["value"]
        return self.root

    @validate("value", "v_model", "file")
    def _keep_selection_in_root(self, proposal):
        selection = proposal["value"]
        if not self.multiple:
            if not isinstance(selection, str):
                raise TraitError("A list of paths needs multiple=True")
            return selection if not selection or self._allows(selection) else ""

        paths = [selection] if isinstance(selection, str) else selection
        # the browser can send any list: each path is checked like a single one
        return list(dict.fromkeys(p for p in paths if p and self._allows(p)))

    @observe("multiple")
    def _clear_on_mode_change(self, change):
        # Also runs in __init__, where it turns the default "" into [] and keeps
        # a list passed with multiple=True.
        kind, empty = (list, []) if change["new"] else (str, "")
        for name in ("value", "v_model", "file"):
            if not isinstance(getattr(self, name), kind):
                setattr(self, name, empty)

    def set_state(self, sync_data):
        """Apply browser state, except the settings that Python sets."""
        python_only = ("root", "multiple", "select_folders")
        sync_data = {k: v for k, v in sync_data.items() if k not in python_only}
        super().set_state(sync_data)

    def load_files(self, *_):
        """Load the files in the current folder."""
        if self.filesystem is None:
            return

        log.debug(f"Loading files in {self.current_folder} with root {self.root}")
        try:
            self.loading = True
            file_list = self.filesystem.list(self.current_folder, extensions=self.extensions)

            # place the parent directory at the top
            if self.current_folder != self.root:
                parent = str(PurePosixPath(self.current_folder).parent)
                file_list.files.insert(
                    0, FileDetails(name="..", path=parent, type="directory", size=0)
                )

            self.file_list = file_list.model_dump()["files"]

        except Exception as error:
            log.error(f"Failed to load files: {error}")
        finally:
            self.loading = False

    def reset(self):
        """Clear the selection and go back to the first folder."""
        self.value = [] if self.multiple else ""
        if self.filesystem is not None:
            self.current_folder = self.initial_folder

    def select_file(self, path: Union[str, Path]):
        """Select a file, or add it to the selection with ``multiple=True``."""
        if self.filesystem is None or not self._allows(str(path)):
            raise ValueError(f"{path} is not a file this input can select")
        path = self.filesystem.resolve(path)

        if isinstance(self.filesystem, LocalFileSystem) and not Path(path).is_file():
            raise Exception(f"{path} is not a file")

        self.current_folder = str(path.parent)
        self.value = [*self.value, str(path)] if self.multiple else str(path)


def __getattr__(name: str):
    if name == "FileInputComponent":
        import warnings

        warnings.warn(
            "FileInputComponent has moved to pysepal.solara.components.inputs.file_input. "
            "Importing from pysepal.sepalwidgets.file_input is deprecated and will be "
            "removed in a future version.",
            DeprecationWarning,
            stacklevel=2,
        )
        from pysepal.solara.components.inputs.file_input import FileInputComponent

        return FileInputComponent
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
