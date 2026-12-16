# Pysepal App Defaults

These are the defaults for a new app unless the user explicitly overrides them.

## Agreed Defaults

- Ask the user to choose the app type explicitly.
- New apps always use `solara.reactive()` AppState.
- New apps never scaffold traitlets observer flows as the primary pattern.
- Always include `component/message/` and the `catalog()`/`msg()` pattern.
- Use live pysepal source discovery instead of a baked-in component list.
- Use `pyproject.toml` as the single source of truth for Python dependencies.
- Do not create `requirements.txt`.
- Create `sepal_environment.yml`.
- Skip `noxfile.py` by default.
- Use a two-pass scaffold:
  - base runnable scaffold
  - notebook/repo-specific enrichment

## Standard Project Structure

```text
project/
├── pyproject.toml
├── sepal_environment.yml
├── .pre-commit-config.yaml
├── component/
│   ├── model/
│   ├── tile/
│   ├── widget/
│   ├── scripts/
│   ├── parameter/
│   └── message/
└── ...
```

## GEE / Container App Files

Default output set:

- `solara_app.py`
- `run_solara.sh`
- `Dockerfile`
- `docker-compose.yml`
- `docker-compose.override.yml` when local overrides are useful
- `supervisord.conf`
- env bootstrap files as needed
- the standard `component/` tree

Auth expectations:

- in production the session comes from the SEPAL headers only; a container never
  falls back to other credentials
- for local development, arm `PYSEPAL_DEV_AUTH=1` (a SEPAL login, with
  `SepalClient`) or `PYSEPAL_LOCAL_EE=1` (your own Earth Engine credentials, no
  `SepalClient`); see "Where credentials come from" in
  `docs/guides/solara-app-builder.md`

GEE execution expectations:

- follow `docs/guides/solara-gee-patterns.md`
- use `solara.lab.use_task`
- use immutable request snapshots
- keep task state mirrored into AppState

User file expectations:

- read, write, list and create user files through `get_current_filesystem()`;
  outputs go under `fs.mkdir("module_results/<module_name>")`
- never write user data to the container filesystem
- do not scaffold `Path`, `os`, `shutil`, `glob`, `open()` or `SepalClient.files`
  for user files
- keep one `fs` code path in local development and SEPAL deployment; do not
  branch to local filesystem writes

## Local / Voila App Files

Default output set:

- `pyproject.toml`
- `sepal_environment.yml`
- notebook or Voila entrypoint files
- the standard `component/` tree

Local apps still use:

- pysepal Solara components, never `pysepal.sepalwidgets`
- `solara.reactive()` AppState
- pyproject-managed Python dependencies
- pre-commit tooling
- `catalog()`/`msg()` i18n structure

pysepal 5 needs ipyvuetify 3. A Voila app in SEPAL's app catalog brings its own
widget frontend: SEPAL's Voila loads the extensions from the app's environment.

## Dependency Defaults

`pyproject.toml` owns Python dependencies. Both templates require
`pysepal>=5` (Vuetify 3 only). Do not pin what pysepal already brings, such as
`ee-client`, `ipyvuetify` or `solara`: pysepal sets their floors.

`sepal_environment.yml` owns conda-level or compiled dependencies and installs the local project with:

```yaml
dependencies:
  - pip
  - pip:
      - -e .
```
