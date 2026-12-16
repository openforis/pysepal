# Solara Component Patterns

> How to write a Solara component for a pysepal app, or for pysepal itself:
> which elements to use, the signature, the hook rules, state, and async work.
> Earth Engine specifics are in [Solara GEE Patterns](./solara-gee-patterns.md),
> user feedback in [Solara Notifications](./solara-notifications.md).

## 1. Elements

Use a Solara component when one exists. Use `reacton.ipyvuetify` (`rv`) when
Solara has none, or when you need Vuetify slots or props that Solara does not
expose.

| Need                                 | Use                                                                            |
| ------------------------------------ | ------------------------------------------------------------------------------ |
| Button                               | `solara.Button(label=..., on_click=...)`                                       |
| Button that starts async work        | `TaskButtonComponent` (see [Async work](#5-async-work))                        |
| Layout                               | `with solara.Column():`, `with solara.Row():`, `with solara.Card("title"):`    |
| Text input                           | `solara.InputText(label, value=...)`                                           |
| Select with headers or grouped items | `rv.Select(items=..., v_model=..., on_v_model=...)`                            |
| Tabs                                 | `with solara.lab.Tabs(value=...):` and one `with solara.lab.Tab("Name"):` each |
| Menu                                 | `with solara.lab.Menu(activator=solara.Button("Open")):`                       |
| Confirm an action                    | `solara.lab.ConfirmationDialog(open, content=..., on_ok=...)`                  |
| Any other dialog                     | `rv.Dialog(v_model=..., on_v_model=..., children=[...])`                       |
| Show or hide an element              | Render it inside `if visible.value:`                                           |
| Loading state                        | A reactive bool bound to the element's `loading=`                              |
| Message about a task (done, failed)  | A toast from `use_notifications()`, never an inline `solara.Success` / `Error` |

`solara.Select` takes a flat list of values; `rv.Select` takes Vuetify items,
so it handles headers, dividers and disabled items.

### Write for Vuetify 3

pysepal runs on ipyvuetify 3 (Vuetify 3). Every `rv.*` call and every `.vue`
template uses Vuetify 3 names:

- `density`, `size` and `variant` replace `dense`, `small` / `large` and
  `outlined` / `text`.
- `v-list-item-content`, `v-flex` and `v-tabs-items` do not exist.
- Activator slots bind `props`, not `on`. Select items read `title`, not `text`.
- The full table is in [migrating-to-pysepal-5.md](./migrating-to-pysepal-5.md);
  the template rules are in [ipyvuetify-widgets.md](./ipyvuetify-widgets.md).
- Vue reports an unknown component only in the browser console. Render the
  component with `scripts/browser_probe.mjs --console`
  ([browser-testing.md](./browser-testing.md)).

## 2. Component Signature

A component that holds a value takes `value` / `on_value`:

```python
from typing import Callable, Optional, Union

import solara


@solara.component
def MyComponent(
    value: Union[str, solara.Reactive[str]] = "",
    on_value: Optional[Callable[[str], None]] = None,
    loading: Union[bool, solara.Reactive[bool]] = False,
    on_loading: Optional[Callable[[bool], None]] = None,
):
    """Component docstring (Google convention).

    Args:
        value: The current value. Can be reactive.
        on_value: Callback when value changes.
        loading: Whether the component is loading.
        on_loading: Callback when loading state changes.
    """
    # Wrap value/on_value into a single reactive: this is the standard idiom
    reactive_value = solara.use_reactive(value, on_value)
    reactive_loading = solara.use_reactive(loading, on_loading)
    del value, on_value, loading, on_loading  # Prevent accidental use of raw params

    with solara.Column():
        solara.Text(f"Value: {reactive_value.value}")
```

**Why `del value, on_value`?** It stops the body from using the raw parameter
instead of the reactive wrapper. `AoiView` and `AdminLevelSelector` do it.

**Why `value/on_value`?** It is Solara's controlled component pattern. The parent
can:

- pass a plain value (the component manages its own state);
- pass a `solara.Reactive` (the parent controls the state);
- pass an `on_value` callback (the parent reacts to changes).

A self-contained component with no parent-controlled state, such as
`AdminButton`, takes neither.

## 3. Hook Rules

**THE RULE: Hooks must be called in the same order on every render.**

Hooks: `use_state`, `use_effect`, `use_memo`, `use_ref`, `use_reactive`,
`use_task`.

### Pattern 1: NO hooks inside conditionals

```python
# WRONG
@solara.component
def MyComponent(data):
    if data:
        count, set_count = solara.use_state(0)  # BREAKS: hook inside conditional

# CORRECT
@solara.component
def MyComponent(data):
    count, set_count = solara.use_state(0)  # Always called
    # Use data conditionally AFTER hooks
    if data:
        solara.Text(f"Count: {count}")
```

### Pattern 2: NO hooks after early returns

```python
# WRONG
@solara.component
def MyComponent(data):
    if not data:
        return solara.Text("No data")  # Skips hooks below!
    value = solara.use_memo(lambda: expensive(data), [data])

# CORRECT
@solara.component
def MyComponent(data):
    value = solara.use_memo(lambda: expensive(data) if data else None, [data])
    if not data:
        return solara.Text("No data")  # Safe: hooks already called
    solara.Text(f"Result: {value}")
```

### Pattern 2b: State resets from remounts

When the parent conditionally inserts or removes siblings BEFORE a stateful
child, the child is **remounted** (its state resets), not just re-rendered.

```python
# WRONG: Child remounts when data changes (sibling count changes)
@solara.component
def Page():
    data = solara.use_reactive(None)
    with solara.Column():
        if data.value is None:
            solara.Text("No data yet")
        else:
            solara.Text(f"{len(data.value)} rows")
            solara.Markdown("Extra UI")  # Changes sibling count!
        Child()  # Gets remounted, loses state

# CORRECT: Wrap conditional siblings in a stable container
@solara.component
def Page():
    data = solara.use_reactive(None)
    with solara.Column():
        with solara.Column():  # Stable wrapper
            if data.value is None:
                solara.Text("No data yet")
            else:
                solara.Text(f"{len(data.value)} rows")
                solara.Markdown("Extra UI")
        Child()  # Same slot, state preserved
```

**Rule of thumb**: never change the number or order of siblings before a
stateful component. Use stable wrappers.

### Pattern 3: NO hooks in different branches

```python
# WRONG
@solara.component
def MyComponent(data):
    if len(data) > 0:
        avg, set_avg = solara.use_state(0)  # Different hook count per branch!
    else:
        pass

# CORRECT
@solara.component
def MyComponent(data):
    avg, set_avg = solara.use_state(None)  # Always called
    def _update():
        set_avg(calc_avg(data) if data else None)
    solara.use_effect(_update, [data])
```

### Pattern 4: NO hooks inside loops

```python
# WRONG
@solara.component
def MyComponent(items):
    for item in items:
        count = solara.use_state(0)  # Variable hook count!

# CORRECT: one state dict, or child components
@solara.component
def MyComponent(items):
    counts = solara.use_state({})
    for item in items:
        ItemChild(item)  # Each child manages its own hooks
```

### Hook Checklist

Before submitting any Solara component, verify:

- [ ] All `use_*` calls are at the TOP of the component function
- [ ] All `use_*` calls happen in the SAME ORDER every render
- [ ] NO `use_*` calls inside `if/else` blocks
- [ ] NO `use_*` calls inside loops with variable iterations
- [ ] NO `use_*` calls AFTER early `return` statements
- [ ] NO `use_*` calls in `try/except` where try might skip hooks
- [ ] Conditional logic is INSIDE hook callbacks, not around hook calls
- [ ] Conditional rendering happens AFTER all hooks

## 4. State Management

### Module-level reactive (shared/app-wide state)

```python
# At module level: shared across all component instances of one connection
selected_method = solara.reactive("")
is_loading = solara.reactive(False)

@solara.component
def MyComponent():
    # Read: selected_method.value
    # Write: selected_method.value = "new" or selected_method.set("new")
    solara.Text(f"Method: {selected_method.value}")
```

### AppState singleton (complex apps)

For apps with many reactive variables, use a state class:

```python
class AppState:
    def __init__(self):
        self.file_path = solara.reactive(None)
        self.is_processing = solara.reactive(False)
        self.results = solara.reactive(None)
        self.class_areas = solara.reactive({})

    def is_ready_for_calculation(self) -> bool:
        """Validation helper: checks all preconditions before allowing computation."""
        return self.file_path.value is not None and not self.is_processing.value

    def update_class_areas(self, class_id: str, area: float):
        """Always replace with a new object; never mutate .value in place."""
        updated = self.class_areas.value.copy()
        updated[class_id] = area
        self.class_areas.value = updated  # New object triggers re-render

app_state = AppState()  # Singleton
```

### Component-local state

```python
@solara.component
def MyComponent():
    # use_state: simple local state (returns value + setter)
    count, set_count = solara.use_state(0)

    # use_reactive: local reactive (returns Reactive object)
    # Preferred when passing state to child components
    method = solara.use_reactive("ADMIN0")

    # use_ref: mutable value that does NOT trigger re-renders
    # Useful for breaking sync loops or tracking previous values
    prev_method = solara.use_ref(method.value)
    if prev_method.current != method.value:
        # Method changed: do something
        prev_method.current = method.value
```

### When to use which

| Pattern                             | When to use                                                                |
| ----------------------------------- | -------------------------------------------------------------------------- |
| `solara.reactive()` at module level | App-wide state shared across components                                    |
| `AppState` singleton                | Many related reactive variables                                            |
| `solara.use_state()`                | Simple component-local state (value + setter)                              |
| `solara.use_reactive()`             | Component-local state passed to children                                   |
| `solara.use_ref()`                  | Mutable value that should NOT trigger re-renders (prev values, sync flags) |
| `value/on_value` params             | Component inputs controlled by parent                                      |

### Editable drafts and published values

Use `solara.use_reactive(value, on_value)` directly when the editable value is also
the component's output. A composite form sometimes needs a separate draft: a points
picker must keep the selected CSV and column choices while publishing `None` until
all required columns are selected.

Keep related editable fields in one draft dict or object. A user changing the file
should replace that draft and reset dependent column choices together. An external
restore supplies the whole selection, including its column choices. Async loaders
return available options; they should not replay an earlier restore over newer edits.

pysepal's vector, points and asset selectors do this with the internal
`_use_draft` helper (`pysepal/solara/hooks.py`):

- It returns a reactive draft and a `publish(output)` callback.
- External value changes replace the draft, including a change to `None`.
- Publishing an output leaves the draft intact. Use `publish(None)` to report an
  incomplete selection without discarding the user's edits.
- Setting a value equal to the current published value produces no change event.
  Resetting an incomplete form that already publishes `None` needs an explicit
  reset action; `AoiView` exposes this through `clear_ref`.

`_use_draft` is private, not an app API. Apps use the selectors' public
`value` / `on_value`. It is not needed for ordinary inputs or for loading flags
and option lists.

For AOI persistence, the **draft** is the editable form, the **spec** records the
selection inputs, and the **result** holds the processed AOI. See
[Persist and restore an AOI](solara-app-builder.md#persist-and-restore-an-aoi) for
the public API and clear behavior.

## 5. Async Work

Run anything slow in `solara.lab.use_task`. Start it from a
`TaskButtonComponent`, report its progress and failure through
`notifications.track(...)`, and publish its result from an effect:

```python
import solara

from pysepal.solara.components.task_button import TaskButtonComponent, use_task_button
from pysepal.solara.notifications import use_notifications


@solara.component
def StatsPanel(request):
    notifications = use_notifications()
    result = solara.use_reactive(None)

    @solara.lab.use_task(dependencies=None, raise_error=False, prefer_threaded=False)
    async def fetch(snapshot):
        # track() shows the running task, and turns an exception into an error toast
        with notifications.track("Loading statistics"):
            return await compute_stats(snapshot)

    def publish():
        if fetch.finished and fetch.value is not None:
            result.set(fetch.value)
            notifications.success("Statistics ready")

    solara.use_effect(publish, [fetch.finished, fetch.value])

    btn_props = use_task_button(fetch, on_start=lambda: fetch(request))
    TaskButtonComponent(label="Compute", **btn_props, block=True)

    if result.value is not None:
        StatsTable(result.value)
```

The result is shown as content (`StatsTable`); the events around it (running,
done, failed) are notifications. Do not render `solara.Info`, `Success` or
`Error` for them. [Solara Notifications](./solara-notifications.md) has the
full API.

### Internal task state and result publication

For component-internal loading, derive option lists from `task.value` when
`task.finished`, and loading indicators from `task.pending`. Separate reactive
copies and effects that keep those copies synchronized are unnecessary. Include
all inputs that determine the request in the task dependencies, such as both the
file path and selected column. See the
[column-loading example](solara-gee-patterns.md#blocking-io-in-solara-components).

When a result must outlive the component, publish it into parent-owned state from
an effect after `task.finished`. Task functions return the result; completion
callbacks run in that effect. A callback may hide or unmount the component, so
calling it inside a still-running task can trigger cleanup during that task.
The same effect can expose `loading`/`on_loading` when a parent needs it.

Cancel pending work when a restore or clear supersedes a manually started request,
even if the new selection will not start another run. On unmount, cancel work and
release resources owned by the component while preserving parent-owned results;
an explicit clear is what resets those results. If cleanup can run inside the task
itself, guard cancellation with `task.pending and not task.is_current()`.

Cancellation cannot undo side effects already performed by a task or stop a
blocking operation already running through `asyncio.to_thread`. Prefer returned
outcomes over writes to external state, and guard unavoidable side effects against
an obsolete request or an unmounted owner after an `await`.

### Key rules

- **Always provide `dependencies`**: omitting them runs the task on every render.
- **`dependencies=[]`** runs once on mount.
- **`dependencies=None`** runs only when called, for example from a button.
- **`prefer_threaded=False`** for coroutines that await Earth Engine or the
  user's files, so they stay on Solara's event loop.
- **`asyncio.to_thread(...)`** only for blocking local work: CPU-heavy
  processing, or a library that only reads local files.
- **Batch state updates**: don't set state on every loop iteration.

### Effects for reactive calculations

```python
@solara.component
def MyComponent():
    result = solara.use_reactive(None)

    def auto_calculate():
        if app_state.is_ready_for_calculation():
            result.set(compute(app_state.file_path.value))

    solara.use_effect(auto_calculate, [
        app_state.target_error.value,
        app_state.confidence_level.value,
    ])
```

Keep the calculation quick: an effect runs on the render thread. Anything over
about 100 ms goes in a task.

## 6. Anti-Patterns

### Mutating reactive values in place

```python
# WRONG: Solara won't detect the change
my_list = solara.reactive([1, 2, 3])
my_list.value.append(4)  # Mutation, no re-render!

# CORRECT: Replace with a new object
my_list.value = [*my_list.value, 4]
```

### Returning different root widgets per state

```python
# WRONG: Solara keeps the first root alive
@solara.component
def MyComponent(has_data):
    if has_data:
        return solara.Card("Data view")  # Different root!
    else:
        return solara.Text("No data")    # Different root!

# CORRECT: Stable root, swap children
@solara.component
def MyComponent(has_data):
    with solara.Column():  # Stable root
        if has_data:
            solara.Card("Data view")
        else:
            solara.Text("No data")
```

### Hot reload masking bugs

Hot reloads rebuild the widget tree from scratch and can hide structural issues.
If a reactive value changes but the component doesn't re-render, the fix is to
ensure a stable root element, not to rely on hot reload.

### Imperative widget manipulation

```python
# WRONG: imperative
widget.children = [new_child]
widget.disabled = True

# CORRECT: declarative
@solara.component
def MyComponent():
    visible = solara.use_reactive(True)
    if visible.value:
        solara.Button("Click", disabled=not ready)
```

## 7. Checklist

- [ ] All hooks at the top, same order every render (see the Hook Checklist)
- [ ] Stable root element (no conditional root returns)
- [ ] No in-place mutation of reactive values
- [ ] `value/on_value` for a component that holds a value, and
      `del value, on_value` after `use_reactive`
- [ ] Slow work in `use_task`, started from a `TaskButtonComponent`
- [ ] Task feedback through notifications, not inline alerts
- [ ] Vuetify 3 names in every `rv.*` call and template
- [ ] Google-convention docstring with an Args section

## 8. Reference Examples

- **`AdminButton`** (`pysepal/solara/components/admin.py`): `use_state` for
  local state, `rv.Dialog` and tabs, conditional rendering.
- **`AoiView`** (`pysepal/solara/components/aoi/aoi_view.py`): the
  `value/on_value` pattern, `use_reactive` + `del`, `use_effect` for side
  effects, `use_task` for async processing, a stable render tree, cleanup on
  unmount.
- **`demo_apps/solara_map_app`**: a full app. AppState, the `MapApp` shell,
  tasks with notifications, effects for derived state.
