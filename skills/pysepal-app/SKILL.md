---
name: pysepal-app
description: Scaffold or update pysepal Solara and Voila apps using current pysepal architecture. Use when creating a new pysepal app, restructuring an existing app to follow pysepal patterns, mapping notebook logic into a pysepal app, choosing between local/Voila and GEE/container app layouts, wiring session-backed GEE flows, integrating MapApp, or adding user-facing notifications with NotificationProvider and use_notifications. Only for standalone SEPAL apps built on pysepal, never for the SEPAL platform codebase itself.
---

# Pysepal App

Use this skill when building or restructuring pysepal applications.

## Version check

This skill documents pysepal 4.4.1. Compare that with the pysepal installed in
the app's environment before relying on any API detail here:

```bash
python -c "import importlib.metadata as m; print(m.version('pysepal'))"
```

If the two differ, say so up front. Wherever this skill and the installed package
disagree, the installed package's docstrings win. Suggest `claude plugin update pysepal` when the skill is behind, or upgrading pysepal when the app is behind.

## Read These Sources First

Always inspect the live repository before writing code. `docs/guides/...` paths
are relative to the pysepal repo root: `${CLAUDE_PLUGIN_ROOT}` under a plugin
install, otherwise your local pysepal checkout.

For app architecture:

- `docs/guides/solara-app-builder.md`
- `docs/guides/solara-gee-patterns.md` for async GEE work
- `docs/guides/solara-notifications.md` when the app has async work, task progress, toasts, or `MapApp`
- `docs/guides/solara-component-patterns.md` for hooks, state and async patterns inside components
- `docs/guides/solara-export.md` when the app produces `ee.Image` or `ee.FeatureCollection` layers users can export
- `docs/guides/solara-mapapp-component.md` when the app uses `MapApp`
- `docs/guides/migrating-to-pysepal-5.md` when the app imports `pysepal.sepalwidgets` or another name pysepal 5 no longer has, or has Vuetify 2 code
- `docs/guides/ipyvuetify-widgets.md` when creating or extending `VuetifyTemplate`/Vue-backed widgets

For repo-specific defaults and scaffold workflow:

- `references/defaults.md`
- `references/file-matrix.md`
- `references/scaffold-workflow.md`
- `references/existing-repo-rules.md`
- `references/validation-checklist.md`

## Core Rules

- New Solara apps use `solara.reactive()` AppState.
- The map shell is `MapApp(...)` from `pysepal.solara.components.map_app`.
- pysepal 5 is Vuetify 3 only and has no `pysepal.sepalwidgets`: build the UI from the Solara components.
- Write the app's own `rv.*`, `solara.v` and `.vue` code for Vuetify 3 (`size="small"`, `density="compact"`, `variant=...`), with no `IPYVUETIFY_V3` branch; see "Vuetify 3" in the `pysepal` skill.
- A Voila app in SEPAL's app catalog brings its own widget frontend (SEPAL's Voila loads the extensions from the app's environment), so it can require pysepal 5 as soon as its code is ready.
- New GEE flows use `solara.lab.use_task(..., prefer_threaded=False)`.
- Retrieve session-bound interfaces inside components with `get_current_gee_interface()` and related getters.
- An app needing neither GEE, `SepalClient` nor Drive omits `@with_sepal_sessions` and keeps `setup_sessions()`; see "Apps that don't use Earth Engine" in `docs/guides/solara-app-builder.md`.
- Never construct a bare `GEEInterface()` in a container app: it raises `SepalSessionError` in a per-connection runtime. Pass `gee_interface=get_current_gee_interface()` to `SepalMap`, `AoiModel`, asset inputs and `process_admin`, or `SepalMap(gee=False)` when the map has no Earth Engine layers.
- Every app reads, writes, lists and creates user files through `get_current_filesystem()`; see "User File Rules".
- Never use `Path`, `os`, `shutil`, `glob` or `open()` on user files, and never `SepalClient.files`.
- Route every user-facing string through `msg()` from `component/message` (a `catalog()`), and give `MapApp` `locales=messages.available_locales()`.
- Never run Earth Engine through the global `ee` (`.getInfo()`, `ee.data.*`, `ee.batch`) and never call `ee.Initialize()`: every call goes through `get_current_gee_interface()` under `@with_sepal_sessions`. The global `ee` only builds expressions, and pysepal's map and AOI components load it.
- Do not scaffold new traitlets `.observe()` architectures as the primary pattern for new apps.
- Do not scaffold `gee_interface.create_task()` as the default for new Solara GEE apps.
- Use the live pysepal source tree to confirm component names and APIs before writing imports.

## User File Rules

`fs = get_current_filesystem()` (from `pysepal.solara`) holds the current
user's files in every runtime: the home folder in Voila, a notebook or a SEPAL
sandbox, and the user's SEPAL workspace through their session in a shared
container. Call it in the render or at the start of a task, and pass `fs` to the
scripts that need it:

- `fs.list(folder, extensions=[...])` to browse a folder
- `fs.read_bytes(path)`, `fs.read_text(path)` or `fs.read_json(path)` to read a
  file
- `fs.write(path, content, overwrite=...)` to write a file in an existing folder
- `fs.mkdir(path)` to create a folder (and its parents); it returns the folder
  as a `PurePosixPath`
- `with fs.local_copy(path) as local:` for a reader that only opens local files,
  such as `gpd.read_file` (a shapefile brings its sidecar files)
- an `*_async` twin of each, for a `use_task` body

Paths are absolute under `fs.root` (`/home/sepal-user` on SEPAL), and a
relative path is taken from the root. The app's outputs go in its results
folder:

```python
results = fs.mkdir("module_results/<module_name>")
fs.write(results / "report.csv", csv_text, overwrite=True)
```

Do not branch on a deploy or local mode to write user data with `Path`, `os`,
`shutil`, `glob`, `open()` or `SepalClient.files`: one `fs` code path serves
every runtime. Container-local access is only for read-only packaged assets,
templates and the app's own source files.

## Notification Rules

When a new pysepal Solara app has async work or user-visible state transitions:

- mount `NotificationProvider()` once in the app shell or shared layout
- call `use_notifications()` inside pages, tiles, or widgets that own user-facing work
- use `notifications.track(...)` for long-running tasks
- use final success/error/cancel toasts for task completion state
- a component that may render without a provider passes `use_notifications(required=False)` and provides inline fallback UX; without that flag the hook raises `NotificationProviderError`

Scope model:

- notifications are scoped to the current pysepal app runtime session (the Solara server kernel under `solara run`, or the active notebook kernel under Voila or plain Jupyter), not the route
- routes inside one live page share notification history
- separate browser page loads usually create separate kernels and therefore separate histories

Do not design route-local notification isolation unless the user explicitly wants a different bus model.

## Export Rules

When a new pysepal Solara app produces GEE-backed layers users may want to take out of the app:

- declare one `ExportSource` per exportable layer with a lazy `resolve` callable that returns a `ResolvedExport`
- drop `ExportLauncher(sources=sources, button_text=True)` into the right panel or toolbar
- let the dialog publish toasts through the mounted `NotificationProvider`; do not add inline success/error widgets alongside it
- do not build a second custom export UX unless the dialog genuinely cannot cover the requirements; if customization is needed, prefer `use_export_dialog(...)` + `ExportDialog(controller=...)` over re-implementing submission logic
- use canonical file-format values (`"GEO_TIFF"`, `"GEO_JSON"`, `"SHP"`, `"CSV"`, `"KML"`, `"KMZ"`) at the pysepal to ee-client boundary
- do not pin `ee-client` in the app: pysepal sets its floor

## App Shell Guidance

If the app uses `MapApp`, notification UI should live in the same page or shared shell so it can consume the layout CSS variables published by `MapApp`.

Default placement:

- single-page app: provider inside the main `Page()` shell
- multipage app with shared layout: provider in the common layout
- avoid mounting duplicate providers in multiple simultaneously mounted pages

## Working Mode

1. Determine app type and whether the repo is new or existing.
2. Inspect the current file tree and entrypoints.
3. Read the guides above before scaffolding.
4. Choose the default file set from `references/file-matrix.md`.
5. Build a runnable base scaffold first.
6. Map notebook or existing app logic into `component/model`, `component/tile`, `component/widget`, `component/scripts`, `component/parameter`, and `component/message`.
7. Add notifications using the default rules when the app has async work.
8. Run through `references/validation-checklist.md` before handoff.

## Existing Repo Safety

When editing an existing repo:

- patch in place when the current architecture already matches pysepal conventions
- do not silently replace user-owned entrypoints or environment files
- if the repo already has a different notification or task pattern, inspect it before replacing it
- stop and explain conflicts before deleting or rewriting meaningful user code
