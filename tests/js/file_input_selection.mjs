// Drives FileInput.vue's own selection methods, so the browser side of
// multiple mode is tested rather than trusted.
//
// node file_input_selection.mjs <FileInput.vue> <JSON of the widget's trait defaults>
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";

const source = readFileSync(process.argv[2], "utf8");
const script = source.split("<script>")[1].split("</script>")[0];
const traits = JSON.parse(process.argv[3]);

// Evaluated as a CommonJS body that sets module.exports
let now = 10_000;
const module = { exports: {} };
runInNewContext(script, {
  module,
  exports: module.exports,
  window: {},
  Date: { now: () => now },
  setTimeout: () => 0,
});
const component = module.exports;

// Like ipyvue, the synced traits are the component's data: the template must not
// declare them as props, which Vue 3 would read in their place.
assert.equal(component.props, undefined);

function mount(props = {}) {
  const found = [];
  const ticks = [];
  const instance = {
    $refs: {},
    $nextTick: (callback) => callback && ticks.push(callback),
    tick: () => ticks.splice(0).forEach((callback) => callback()),
    found,
    // ipyvue's call of the widget's vue_find_path
    find_path: (path) => found.push(path),
    ...structuredClone(traits),
  };
  Object.assign(instance, component.data(), props);
  for (const [name, method] of Object.entries(component.methods)) {
    instance[name] = method.bind(instance);
  }
  for (const [name, getter] of Object.entries(component.computed)) {
    Object.defineProperty(instance, name, { get: getter.bind(instance) });
  }
  return instance;
}

const file = (path) => ({ name: path.split("/").pop(), path, type: "file" });
const folder = (path) => ({
  name: path.split("/").pop(),
  path,
  type: "directory",
});

// single mode: a click selects one file and closes the menu, as before
const single = mount({ root: "/r", current_folder: "/r", showFileMenu: true });
single.onFileSelect(file("/r/a.csv"));
assert.equal(single.value, "/r/a.csv");
assert.equal(single.showFileMenu, false);
single.onFileSelect(folder("/r/sub"));
assert.equal(single.current_folder, "/r/sub");
single.reset();
assert.equal(single.value, "");

// multiple mode: a click toggles a file and leaves the menu open
const multi = mount({
  multiple: true,
  value: [],
  root: "/r",
  current_folder: "/r",
  showFileMenu: true,
});
assert.equal(multi.countLabel, "");
multi.onFileSelect(file("/r/a.csv"));
assert.deepEqual([...multi.value], ["/r/a.csv"]);
assert.equal(multi.showFileMenu, true);
assert.equal(multi.isSelected(file("/r/a.csv")), true);
assert.equal(multi.countLabel, "1 file");

// a click on a folder enters it, like single mode, and keeps the selection
multi.onFileSelect(folder("/r/sub"));
assert.equal(multi.current_folder, "/r/sub");
assert.deepEqual([...multi.value], ["/r/a.csv"]);

// the second click of a double click on the folder lands in the new listing
// and must not pick the file that took the folder's place
multi.onFileSelect(file("/r/sub/b.csv"));
assert.deepEqual([...multi.value], ["/r/a.csv"]);

now += 1000;
multi.onFileSelect(file("/r/sub/b.csv"));
assert.deepEqual([...multi.value], ["/r/a.csv", "/r/sub/b.csv"]);
assert.equal(multi.countLabel, "2 files");

// the value is replaced, not mutated, so the change syncs to Python
const before = multi.value;
multi.onFileSelect(file("/r/a.csv"));
assert.deepEqual([...multi.value], ["/r/sub/b.csv"]);
assert.deepEqual([...before], ["/r/a.csv", "/r/sub/b.csv"]);

// a row removed from the selected list (the v-select's change) is a new array
multi.onFileSelect(file("/r/sub/c.csv"));
const remaining = ["/r/sub/c.csv"];
multi.setSelection(remaining);
assert.deepEqual([...multi.value], ["/r/sub/c.csv"]);
assert.notEqual(multi.value, remaining);

// clearing clears every path
multi.reset();
assert.deepEqual([...multi.value], []);
assert.equal(multi.countLabel, "");

// a str value from Python before the first sync still reads as a list
assert.deepEqual([...mount({ multiple: true, value: "" }).selectedPaths], []);

// only files have a check, unless the app also selects folders
const files = mount({
  multiple: true,
  value: [],
  root: "/r",
  current_folder: "/r",
});
assert.equal(files.isCheckable(file("/r/a.csv")), true);
assert.equal(files.isCheckable(folder("/r/sub")), false);
assert.equal(mount().isCheckable(file("/r/a.csv")), false);

// with select_folders a folder is selected with its check; its row still opens it
const both = mount({
  multiple: true,
  select_folders: true,
  value: [],
  root: "/r",
  current_folder: "/r",
});
assert.equal(both.isCheckable(folder("/r/sub")), true);
assert.equal(
  both.isCheckable({ name: "..", path: "/", type: "directory" }),
  false
);
both.toggleFile(both.fullPath(folder("/r/sub")));
assert.deepEqual([...both.value], ["/r/sub"]);
assert.equal(both.isSelected(folder("/r/sub")), true);
assert.equal(both.countLabel, "1 item");
both.onFileSelect(folder("/r/sub"));
assert.equal(both.current_folder, "/r/sub");
assert.deepEqual([...both.value], ["/r/sub"]);

// icons and the keyboard-selected row use the Vuetify 3 theme colours
const themed = mount();
assert.equal(themed.getIconColor(file("/r/a.csv")), "secondary-contrast");
// a folder takes SEPAL's folder colour from its class, not a theme colour
assert.equal(themed.getIconColor(folder("/r/sub")), null);
assert.equal(themed.getIconColor(file("/r/notes.xyz")), "anchor");
assert.equal(Object.keys(themed.getItemStyle(0)).length, 0);
assert.equal(Object.keys(themed.getTitleStyle(0)).length, 0);
themed.selectedIndex = 0;
assert.equal(
  themed.getItemStyle(0).borderLeft,
  "3px solid rgb(var(--v-theme-primary))"
);
assert.equal(themed.getTitleStyle(0).color, "rgb(var(--v-theme-primary))");

// a path pasted in the search box goes to Python to find; other text only
// filters
const paste = (text) => ({
  clipboardData: { getData: () => text },
  preventDefault() {},
});
const search = mount({ root: "/r", current_folder: "/r" });
search.onSearchPaste(paste("table"));
assert.deepEqual(search.found, []);
search.onSearchPaste(paste(" /r/sub/table.csv\n"));
assert.deepEqual(search.found, ["/r/sub/table.csv"]);
assert.equal(search.searchQuery, "/r/sub/table.csv");

// Enter on a typed path finds it too
search.searchQuery = "/r/sub";
search.handleKeydown({ key: "Enter", preventDefault() {} });
assert.deepEqual(search.found, ["/r/sub/table.csv", "/r/sub"]);

// once found, its name is searched in its folder and it is highlighted, not
// picked: the first match would be another one
const shown = mount({
  root: "/r",
  current_folder: "/r/sub",
  file_list: [file("/r/sub/a_table.csv"), file("/r/sub/table.csv")],
});
shown.showFound("/r/sub/table.csv");
shown.tick();
assert.equal(shown.searchQuery, "table.csv");
assert.equal(shown.selectedIndex, 1);
assert.equal(shown.value, "");

// the root has no folder to be found in: it is just shown
const top = mount({ root: "/r", current_folder: "/r", searchQuery: "/r/" });
top.showFound("/r");
assert.equal(top.searchQuery, "");

// back in a folder, the one just left is highlighted, as in a file manager
const back = mount({ root: "/r", current_folder: "/r/a/b/c" });
back.navigateToParent();
assert.equal(back.current_folder, "/r/a/b");
back.file_list = [folder("/r/a/b/x"), folder("/r/a/b/c"), file("/r/a/b/y.csv")];
back.highlightReturn();
assert.equal(back.selectedIndex, 1);

// a jump up several folders highlights the one on the way down
back.current_folder = "/r/a/b/c";
back.navigateToPath("/r");
back.file_list = [folder("/r/a"), folder("/r/z")];
back.highlightReturn();
assert.equal(back.selectedIndex, 0);

// entering a folder highlights nothing
back.onFileSelect(folder("/r/z"));
back.file_list = [file("/r/z/k.csv")];
back.highlightReturn();
assert.equal(back.selectedIndex, null);

// so does the remote root, the empty path
const remote = mount({ root: "", current_folder: "data/raw" });
remote.navigateToPath("");
remote.file_list = [folder("data"), folder("other")];
remote.highlightReturn();
assert.equal(remote.selectedIndex, 0);

// a new listing highlights the folder left a tick later, after the
// filteredItems watcher clears the old highlight
const later = mount({ root: "/r", current_folder: "/r/a" });
later.navigateToParent();
later.file_list = [folder("/r/a"), folder("/r/b")];
component.watch.file_list.call(later);
assert.equal(later.selectedIndex, null);
later.tick();
assert.equal(later.selectedIndex, 0);

// an error shows only while the search holds the path it is about, and the
// browser never clears path_error: its clear could wipe the next find's error
const errors = mount({ root: "/r", current_folder: "/r" });
const answer = (error) => {
  errors.path_error = error;
  component.watch.path_error.call(errors);
};
errors.onSearchPaste(paste("/r/bad1"));
answer("/r/bad1 is missing");
assert.equal(errors.pathError, "/r/bad1 is missing");
errors.onSearchPaste(paste("/r/bad2"));
component.watch.searchQuery.call(errors);
assert.equal(errors.path_error, "/r/bad1 is missing");
assert.equal(errors.pathError, "");
answer("/r/bad2 is missing");
assert.equal(errors.pathError, "/r/bad2 is missing");
errors.searchQuery = "/r/bad";
assert.equal(errors.pathError, "");

// the same path again: Python's error does not change, and still shows
errors.onSearchPaste(paste("/r/bad2"));
assert.equal(errors.pathError, "/r/bad2 is missing");

// "…" unmounts while the crumbs are refitted: its menu must not come back open
const crumbs = mount({ root: "/r", current_folder: "/r/a/b/c" });
crumbs.hiddenCrumbsOpen = true;
crumbs.refitCrumbs();
assert.equal(crumbs.hiddenCrumbsOpen, false);

// a found path is shown once and cleared, so the same path pasted again shows
const again = mount({
  root: "/r",
  current_folder: "/r/sub",
  file_list: [file("/r/sub/table.csv")],
});
component.watch.found_path.call(again, "/r/sub/table.csv");
assert.equal(again.found_path, "");
assert.equal(again.searchQuery, "table.csv");
