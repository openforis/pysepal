# Validation Checklist

Run this checklist before presenting the finished scaffold.

## Required Checks

- The user explicitly chose the app type.
- The generated structure matches the chosen app family.
- New app state uses `solara.reactive()`.
- No new traitlets observer architecture was scaffolded.
- Every pysepal name the app imports exists in the live discovery output.
- Nothing imports `pysepal.sepalwidgets`.
- Map apps use `MapApp(...)` from `pysepal.solara.components.map_app`, with no
  `.element`, `model=`, `theme_toggle=` or `language_selector=`.
- The app's own `rv.*`, `solara.v` and `.vue` code is Vuetify 3, with no
  `IPYVUETIFY_V3` branch.
- The app requires `pysepal>=5` and does not pin `ipyvuetify<3`.
- GEE flows inside Solara components avoid blocking sync calls.
- User-file operations go through `get_current_filesystem()`, not `Path`, `os`,
  `shutil`, `glob`, `open()` or `SepalClient.files`.
- The app does not pin `ee-client` or another dependency pysepal brings.
- Every user-facing string goes through `msg()`, and `MapApp` gets
  `locales=messages.available_locales()`.
- No inline `solara.Info`/`Error`/`Success` for events: they go through
  `NotificationProvider` and `use_notifications()`.
- `pyproject.toml` is the source of truth for Python dependencies.
- `requirements.txt` was not generated.
- `sepal_environment.yml` installs the project with `-e .`.
- `component/message/` exists.
- Existing repo edits, if any, do not silently replace user-owned architecture.

## GEE-Specific Checks

- `with_sepal_sessions` is used where session-bound behavior is required.
- Nothing runs Earth Engine through the global `ee` (`.getInfo()`, `ee.data.*`,
  `ee.batch`) or calls `ee.Initialize()`; every call goes through
  `get_current_gee_interface()`.
- `get_current_gee_interface()` is called inside components, not at module level.
- `solara.lab.use_task` is used for non-blocking GEE flows.
- direct UI-sized results use async getters
- long-running work uses export submission methods

## Handoff Checks

- The user summary clearly distinguishes ready code from stubs.
- Missing mappings to pysepal components are stated explicitly.
